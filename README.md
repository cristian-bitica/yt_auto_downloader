# yt_auto_downloader

A continuous monitoring service that watches a YouTube playlist and automatically downloads any newly added songs in the **best available audio quality**.

## How It Works

1. On startup, it lists the playlist's videos anonymously via yt-dlp — no API key, OAuth, or cookies file is required.
2. Any video not yet in the local download history is downloaded at the highest available audio bitrate, also anonymously.
3. If a video is marked "made for kids", yt-dlp's default player client rejects it; the service automatically retries once using the `tv_samsung` player client (using an external JS runtime for signature decoding, if one is available on `PATH`) before giving up.
4. The service sleeps for **15 minutes** and repeats — forever.

Downloaded tracks are saved to the `audio/` directory. A `downloaded_history.txt` file prevents re-downloading files that already exist.

---

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (for local development) or Docker + Docker Compose (for containerised deployment)
- Optional: `deno`, `node`, or `bun` on `PATH` — improves success for "made for kids" videos, which need an external JS runtime for signature decoding. Without one, those videos may still fail to download.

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

No sign-in or authentication is needed — the playlist is read and downloaded anonymously.

---

## Running with Docker Compose (Recommended for Servers)

Docker Compose is the easiest way to keep the service running continuously on a server or NAS.

### 1. Prepare local files

Docker needs these files to exist on the host before it can bind-mount them:

```bash
touch downloaded_history.txt
mkdir -p audio
```

### 2. Run in the background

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
# Unit tests
uv run pytest tests/ -q

# Gherkin acceptance tests (parses features/*.feature, generates, then runs)
bash acceptance/run_acceptance.sh

# Property-based tests (separate explicit step; invariants, round trips, ordering)
uv run pytest property_tests/ -q

# Soft Gherkin acceptance mutation (APS gherkin-mutator, per feature file)
gherkin-mutator --feature features/<area>/<name>.feature \
  --work-dir ./tmp/acc-mutation/<name> --workers 4 --level soft \
  --runner-worker "uv run python3 -m acceptance.mutation_runner_worker"
```

---

## Project Structure

```
yt_auto_downloader/
├── src/
│   └── main.py                      # Main monitoring service
├── tests/
│   ├── conftest.py                  # Shared pytest fixtures (e.g. mocked yt-dlp)
│   └── test_main.py                 # Unit tests (pytest)
├── property_tests/
│   └── test_main_properties.py      # Property-based tests (pytest + Hypothesis)
├── acceptance/
│   ├── generate_tests.py            # Gherkin IR -> generated pytest modules
│   ├── steps.py                     # Step handler registry for generated tests
│   ├── mutation_runner_worker.py    # Runner-worker adapter for gherkin-mutator
│   └── run_acceptance.sh            # Full acceptance pipeline entrypoint
├── features/                        # Gherkin acceptance feature files
├── audio/                           # Downloaded audio files (gitignored)
├── downloaded_history.txt           # Download history (gitignored)
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```
