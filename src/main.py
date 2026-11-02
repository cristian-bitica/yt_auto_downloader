import os
import shutil
import sys
import time

import yt_dlp

# Configuration
CHECK_INTERVAL_SECONDS = 60 * 15  # Check every 15 minutes
HISTORY_FILE = os.path.join("data", "downloaded_history.txt")
DOWNLOAD_DIR = "audio"
PLAYLIST_ID = os.getenv(
    "PLAYLIST_ID", "PLRUZV_kr2rb7NWArcO5rg4iuNSat16bEm"
)  # Can be set via env var

# Tools yt-dlp shells out to: deno solves YouTube's JS challenges (without it
# yt-dlp cannot use the tv_samsung client that serves "made for kids" videos)
# and ffmpeg converts the audio to mp3.
REQUIRED_TOOLS = ("deno", "ffmpeg")

# A failing video is retried on later checks after 1h, 2h, 4h and 8h, then left
# alone until the service restarts.
MAX_DOWNLOAD_ATTEMPTS = 5
RETRY_BACKOFF_SECONDS = 60 * 60

# When YouTube signals that this IP is rate limited or blocked, stop making
# requests for a while rather than making it worse.
BLOCKED_BACKOFF_SECONDS = 60 * 60 * 6
# Keep these specific: "Sign in to confirm" alone would also match age-restricted
# videos, and one such video must not pause the whole service.
BLOCKED_ERROR_MARKERS = (
    "not a bot",
    "your ip is likely being blocked",
    "content isn't available, try again later",
    "rate-limited",
    "http error 429",
    "too many requests",
)


def _is_blocked_error(error):
    """Return True if the error means YouTube is limiting this IP, not just this video."""
    message = str(error).lower()
    return any(marker in message for marker in BLOCKED_ERROR_MARKERS)


def check_prerequisites():
    """Create the data directories and exit if the service could not do its job."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)

    problems = [
        f"{tool} was not found on PATH"
        for tool in REQUIRED_TOOLS
        if not shutil.which(tool)
    ]
    problems += [
        f"{directory} is not writable"
        for directory in (DOWNLOAD_DIR, os.path.dirname(HISTORY_FILE))
        if not os.access(directory, os.W_OK)
    ]
    if problems:
        sys.exit("Cannot start: " + "; ".join(problems))


def load_history():
    """Load previously downloaded video IDs to avoid duplicates."""
    if not os.path.exists(HISTORY_FILE):
        return set()
    with open(HISTORY_FILE, "r") as f:
        return set(line.strip() for line in f.readlines() if line.strip())


def save_to_history(video_id):
    """Save a successfully downloaded video ID to history."""
    with open(HISTORY_FILE, "a") as f:
        f.write(f"{video_id}\n")


def list_playlist_video_ids(playlist_id):
    """List the video IDs in a playlist anonymously using yt-dlp (no API key or OAuth required)."""
    playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}"
    ydl_opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(playlist_url, download=False)
    entries = info.get("entries") or []
    return [entry["id"] for entry in entries if entry]


def _build_ydl_opts():
    """Build the yt-dlp options for an anonymous best-audio download.

    Player clients are deliberately left to yt-dlp: its defaults track YouTube's
    changes, cover "made for kids" videos, and skip clients that would need a PO
    token. No cookies or stored authentication credentials are ever set.
    """
    return {
        # Audio-only streams only. A "/best" fallback would silently accept the
        # low quality combined stream some clients are limited to.
        "format": "bestaudio",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",  # 0 = VBR best quality
            }
        ],
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
        "quiet": False,
        "no_warnings": False,
        # Stay well under YouTube's guest rate limit
        "sleep_interval": 5,
        "max_sleep_interval": 10,
        "sleep_interval_requests": 1,
    }


def download_best_audio(video_id):
    """Downloads the best available audio anonymously using yt-dlp.

    Returns True on success and False if this video failed. Errors meaning
    YouTube is limiting this IP are re-raised so the caller can stop making
    requests altogether.
    """
    video_url = f"https://youtu.be/{video_id}"

    try:
        with yt_dlp.YoutubeDL(_build_ydl_opts()) as ydl:
            info = ydl.extract_info(video_url, download=True)
            print(f"Successfully downloaded: {info.get('title', video_id)}")
            return True
    except Exception as e:
        if _is_blocked_error(e):
            raise
        print(f"Failed to download {video_url}. Error: {e}")
        return False


def _record_failure(video_id, failures):
    """Schedule the next retry of a failed video, or log that it was given up on."""
    attempts = failures.get(video_id, {}).get("attempts", 0) + 1
    delay = RETRY_BACKOFF_SECONDS * 2 ** (attempts - 1)
    failures[video_id] = {"attempts": attempts, "next_attempt_at": time.time() + delay}
    if attempts >= MAX_DOWNLOAD_ATTEMPTS:
        print(f"Giving up on {video_id} after {attempts} attempts until the next restart.")
    else:
        print(f"Will retry {video_id} in {delay // 60} minutes.")


def _is_waiting_to_retry(video_id, failures):
    """Return True if a previously failed video should not be attempted yet."""
    failure = failures.get(video_id)
    if failure is None:
        return False
    return (
        failure["attempts"] >= MAX_DOWNLOAD_ATTEMPTS
        or time.time() < failure["next_attempt_at"]
    )


def check_playlist_once(downloaded_ids, failures=None):
    """Check the playlist once, downloading any video not already in downloaded_ids.

    Only successful downloads are added to downloaded_ids (mutated in place) and
    to the history file. Failures are tracked in the failures dict so they can be
    retried with a backoff. Returns True if a download was attempted.
    """
    if failures is None:
        failures = {}

    print(f"Checking for new videos in playlist: {PLAYLIST_ID}")
    found_new_videos = False
    for video_id in list_playlist_video_ids(PLAYLIST_ID):
        if video_id in downloaded_ids or _is_waiting_to_retry(video_id, failures):
            continue
        found_new_videos = True
        print(f"\nNew video found! ID: {video_id}")
        if download_best_audio(video_id):
            downloaded_ids.add(video_id)
            save_to_history(video_id)
            failures.pop(video_id, None)
        else:
            _record_failure(video_id, failures)
    return found_new_videos


def monitor_playlist():
    print("Starting Playlist Monitoring Service...")
    check_prerequisites()
    downloaded_ids = load_history()
    failures = {}

    while True:
        sleep_seconds = CHECK_INTERVAL_SECONDS
        try:
            if not check_playlist_once(downloaded_ids, failures):
                print("No new videos found.")
        except Exception as e:
            print(f"Error checking playlist: {e}")
            if _is_blocked_error(e):
                print("YouTube is limiting this IP; backing off.")
                sleep_seconds = BLOCKED_BACKOFF_SECONDS

        print(f"Sleeping for {sleep_seconds // 60} minutes before next check...\n")
        time.sleep(sleep_seconds)


if __name__ == "__main__":
    monitor_playlist()
