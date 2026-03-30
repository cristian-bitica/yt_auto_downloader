
import os
import pickle
from pytubefix import YouTube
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
club = "PLRUZV_kr2rb5VksCdf1RVVBEjwLUr5eE5"
kids = "PLRUZV_kr2rb7NWArcO5rg4iuNSat16bEm"
request = youtube.playlistItems().list(part="contentDetails", playlistId=kids, maxResults=50)
response = request.execute()
print(len(response['items']))
for item in response["items"]:
    video_id = item["contentDetails"]["videoId"]
    video_url = f"https://youtu.be/{video_id}"  # &list={kids}&index=1"
    yt_object = YouTube(video_url)
    video_name = yt_object.title
    fmt = 'mp3'
    video = yt_object.streams.get_audio_only(subtype=fmt)
    try:
        video.download(output_path="audio", filename=video_name + f".{fmt}")

    except AttributeError:
        fmt = 'mp4'
        video = yt_object.streams.get_audio_only()

        video.download(output_path="audio", filename=video_name + f".{fmt}")
    print(f"Downloaded {video_name}")