import os
import pickle
import time
from pytubefix import YouTube
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Configuration
CHECK_INTERVAL_SECONDS = 60 * 15 # Check every 15 minutes
HISTORY_FILE = "downloaded_history.txt"
DOWNLOAD_DIR = "audio"
PLAYLIST_ID = os.getenv("PLAYLIST_ID", "PLRUZV_kr2rb7NWArcO5rg4iuNSat16bEm") # Can be set via env var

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

def get_credentials():
    credentials = None
    if os.path.exists("token.pickle"):
        print("Loading Credentials From File...")
        with open("token.pickle", "rb") as token:
            credentials = pickle.load(token)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            print("Refreshing Access Token...")
            credentials.refresh(Request())
        else:
            print("Fetching New Tokens...")
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret_credentials.json",
                scopes=["https://www.googleapis.com/auth/youtube.readonly"],
            )

            flow.run_local_server(port=8091, prompt="consent")
            credentials = flow.credentials

            with open("token.pickle", "wb") as f:
                print("Saving Credentials for Future Use...")
                pickle.dump(credentials, f)
    return credentials

def download_best_audio(video_id):
    """Fetches the video and downloads the best quality audio stream."""
    video_url = f"https://youtu.be/{video_id}"
    try:
        yt_object = YouTube(video_url)
        video_name = yt_object.title
        print(f"Downloading: {video_name}")
        
        # Filter for audio only streams and get the one with the highest bitrate (abr)
        stream = yt_object.streams.filter(only_audio=True).order_by('abr').desc().first()
        
        if stream:
            # We don't force .mp3 since the best audio format might be .webm or .mp4 (m4a).
            # pytubefix will handle adding the correct extension automatically.
            stream.download(output_path=DOWNLOAD_DIR)
            print(f"Successfully downloaded {video_name} at {stream.abr} kbps")
        else:
            print(f"Failed to find any audio stream for {video_name}")
            
    except Exception as e:
        print(f"Failed to download {video_url}. Error: {e}")

def monitor_playlist():
    print("Starting Playlist Monitoring Service...")
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    downloaded_ids = load_history()
    
    credentials = get_credentials()
    youtube = build("youtube", "v3", credentials=credentials)
    
    while True:
        try:
            print(f"Checking for new videos in playlist: {PLAYLIST_ID}")
            # Handle large playlists by paginating until there are no more pages
            next_page_token = None
            found_new_videos = False
            
            while True:
                request = youtube.playlistItems().list(
                    part="contentDetails",
                    playlistId=PLAYLIST_ID,
                    maxResults=50,
                    pageToken=next_page_token
                )
                response = request.execute()
                
                for item in response.get("items", []):
                    video_id = item["contentDetails"]["videoId"]
                    
                    # If this is a new video we haven't seen before
                    if video_id not in downloaded_ids:
                        found_new_videos = True
                        print(f"\nNew video found! ID: {video_id}")
                        download_best_audio(video_id)
                        
                        # Once downloaded successfully, add to history
                        downloaded_ids.add(video_id)
                        save_to_history(video_id)
                
                next_page_token = response.get("nextPageToken")
                if not next_page_token:
                    break
                    
            if not found_new_videos:
                print("No new videos found.")
                
        except Exception as e:
            print(f"Error checking playlist: {e}")
            
        print(f"Sleeping for {CHECK_INTERVAL_SECONDS // 60} minutes before next check...\n")
        time.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    monitor_playlist()