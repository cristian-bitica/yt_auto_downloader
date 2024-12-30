
import os
import pickle
import pytubefix
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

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

        flow.run_local_server(
            port=8091, prompt="consent",

        )
        credentials = flow.credentials

        with open("token.pickle", "wb") as f:
            print("Saving Credentials for Future Use...")
            pickle.dump(credentials, f)

youtube = build("youtube", "v3", credentials=credentials)

request = youtube.playlistItems().list(part="contentDetails", playlistId="PLRUZV_kr2rb5VksCdf1RVVBEjwLUr5eE5")
response = request.execute()

for item in response["items"]:
    video_id = item["contentDetails"]["videoId"]
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    print(video_url)
    yt_object = pytubefix.YouTube(video_url)
    video = yt_object.streams.get_audio_only()
    video_name = yt_object.title
    # video_request = youtube.videos().list(part="snippet", id=video_id)
    # video_response = video_request.execute()
    # video_name = video_response["items"][0]["snippet"]["title"]
    video.download(output_path="audio", filename=video_name + ".m4a")

    break