import os
import time
import yt_dlp

# Configuration
CHECK_INTERVAL_SECONDS = 60 * 15  # Check every 15 minutes
HISTORY_FILE = "downloaded_history.txt"
DOWNLOAD_DIR = "audio"
PLAYLIST_ID = os.getenv("PLAYLIST_ID", "PLRUZV_kr2rb7NWArcO5rg4iuNSat16bEm")  # Can be set via env var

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

def download_best_audio(video_id):
    """Downloads the best available audio anonymously using yt-dlp (handles bot detection natively)."""
    video_url = f"https://youtu.be/{video_id}"
    ydl_opts = {
        # Best audio — converted to mp3 via ffmpeg post-processor
        "format": "bestaudio/best",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "0",  # 0 = VBR best quality
        }],
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
        "quiet": False,
        "no_warnings": False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
            print(f"Successfully downloaded: {info.get('title', video_id)}")
    except Exception as e:
        print(f"Failed to download {video_url}. Error: {e}")

def check_playlist_once(downloaded_ids):
    """Check the playlist once, downloading any video not already in downloaded_ids.

    Mutates downloaded_ids in place and returns True if a new video was found.
    """
    print(f"Checking for new videos in playlist: {PLAYLIST_ID}")
    found_new_videos = False
    for video_id in list_playlist_video_ids(PLAYLIST_ID):
        if video_id not in downloaded_ids:
            found_new_videos = True
            print(f"\nNew video found! ID: {video_id}")
            download_best_audio(video_id)
            downloaded_ids.add(video_id)
            save_to_history(video_id)
    return found_new_videos

def monitor_playlist():
    print("Starting Playlist Monitoring Service...")
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    downloaded_ids = load_history()

    while True:
        try:
            if not check_playlist_once(downloaded_ids):
                print("No new videos found.")
        except Exception as e:
            print(f"Error checking playlist: {e}")

        print(f"Sleeping for {CHECK_INTERVAL_SECONDS // 60} minutes before next check...\n")
        time.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    monitor_playlist()
