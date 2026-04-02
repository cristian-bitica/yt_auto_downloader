# yt_auto_downloader

A continuous monitoring service that watches a YouTube playlist and automatically downloads any newly added songs in the **best available audio quality**.

## How It Works

1. On startup, it authenticates with the YouTube Data API via Google OAuth.
2. It fetches the full playlist (handling pagination for playlists larger than 50 items).
3. Any video not yet in the local download history is downloaded at the highest available audio bitrate.
4. The service sleeps for **15 minutes** and repeats — forever.

Downloaded tracks are saved to the `audio/` directory. A `downloaded_history.txt` file prevents re-downloading files that already exist.

---

## Prerequisites

- Python 3.12+
- A **Google Cloud project** with the **YouTube Data API v3** enabled
- OAuth 2.0 credentials downloaded as `client_secret_credentials.json` in the project root
- [uv](https://github.com/astral-sh/uv) (for local development) or Docker + Docker Compose (for containerised deployment)

### Setting up Google API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. Enable the **YouTube Data API v3** under *APIs & Services → Library*.
4. Under *APIs & Services → Credentials*, create an **OAuth 2.0 Client ID** (type: *Desktop App*).
5. Download the credentials JSON and save it as `client_secret_credentials.json` in the root of this project.

---

## Fixing "Video Not Available" Errors

yt-dlp runs headlessly without a browser session. YouTube sometimes blocks downloads of videos that require you to be logged in (music tracks, members-only content, age-restricted videos) even if the URL opens fine in your browser.

The fix is to export your browser's YouTube cookies and give them to the service.

### Step 1 — Export cookies from your browser

Install the **[Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)** extension (Chrome/Edge/Brave) or equivalent for Firefox.

1. Open [youtube.com](https://youtube.com) and make sure you're logged in.
2. Click the extension icon → **Export** → save the file as `cookies.txt` in the project root.

### Step 2 — Make it available

**Locally:**
```bash
# cookies.txt in the project root is picked up automatically
python src/main.py
```

**Docker / Docker Compose:**
```bash
# The compose file already mounts ./cookies.txt → /app/cookies.txt
touch cookies.txt   # create the file first so Docker doesn't mount it as a directory
# then replace it with your exported cookies
docker compose up -d
```

> [!TIP]
> YouTube cookies expire after ~1–2 years. If downloads start failing again, re-export `cookies.txt` and restart the container with `docker compose restart`.

---

## Running Locally

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure the playlist

Set the `PLAYLIST_ID` environment variable to the ID of the YouTube playlist you want to monitor (the part after `list=` in the URL):

```bash
export PLAYLIST_ID="YOUR_PLAYLIST_ID_HERE"
```

Or just edit the default value directly in `src/main.py`.

### 3. Run the service

```bash
uv run python src/main.py
```

On the **first run**, a browser window will open asking you to sign in and grant the app read access to YouTube. After you approve, a `token.pickle` file is saved locally and reused on all subsequent runs — you won't be asked to log in again.

---

## Running with Docker Compose (Recommended for Servers)

Docker Compose is the easiest way to keep the service running continuously on a server or NAS.

### 1. Prepare local files

Docker needs these files to exist on the host before it can bind-mount them:

```bash
touch token.pickle downloaded_history.txt
mkdir -p audio
```

### 2. First run — complete OAuth authentication

Start the service with port `8091` exposed (needed only for the initial login):

```bash
PLAYLIST_ID="YOUR_PLAYLIST_ID" docker compose up
```

The service will print an authentication URL to the console. Open it in your browser, sign in, and grant access. The `token.pickle` file will be saved to your host machine automatically.

### 3. Run detached in the background

Once authenticated, you can run the service in the background and optionally remove the port mapping from `docker-compose.yml`:

```bash
PLAYLIST_ID="YOUR_PLAYLIST_ID" docker compose up -d
```

Or set `PLAYLIST_ID` in a `.env` file next to `docker-compose.yml` so you don't have to pass it every time:

```env
PLAYLIST_ID=YOUR_PLAYLIST_ID_HERE
```

Then simply:

```bash
docker compose up -d
```

The container is configured with `restart: unless-stopped`, so it will automatically restart after a reboot or crash.

### Useful commands

```bash
# View live logs
docker compose logs -f

# Stop the service
docker compose down
```

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `PLAYLIST_ID` | No | Hardcoded fallback | The YouTube playlist ID to monitor |
| `PYTHONUNBUFFERED` | No | `1` (set in compose) | Ensures logs stream immediately to the console |

---

## Running Tests

```bash
.venv/bin/pytest tests/
```

---

## Project Structure

```
yt_auto_downloader/
├── src/
│   └── main.py                      # Main monitoring service
├── tests/
│   └── test_main.py                 # Unit tests (pytest)
├── audio/                           # Downloaded audio files (gitignored)
├── client_secret_credentials.json   # Google OAuth credentials (gitignored)
├── token.pickle                     # Saved auth token (gitignored)
├── downloaded_history.txt           # Download history (gitignored)
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```
