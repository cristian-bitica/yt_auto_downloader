# yt_auto_downloader

A continuous monitoring service that watches a YouTube playlist and automatically downloads any newly added songs in the **best available audio quality**.

## How It Works

1. On startup, it lists the playlist's videos anonymously via yt-dlp — no API key, OAuth, or cookies file is required.
2. Any video not yet in the local download history is downloaded at the highest available audio bitrate, also anonymously.
3. "Made for kids" videos need no special handling: yt-dlp's default player clients serve them, as long as `deno` is available to solve YouTube's JS challenges.
4. The service sleeps for **15 minutes** and repeats — forever.

Downloaded tracks are saved to the `audio/` directory. `data/downloaded_history.txt` records successful downloads so they are not repeated.

### Staying on good terms with YouTube

- **Throttled:** 5–10 seconds between downloads and 1 second between extraction requests.
- **Failed videos** are not recorded. They are retried after 1h, 2h, 4h and 8h, then left alone until the next restart. Failures are logged.
- **Rate limits and bot checks:** if YouTube signals that the IP is being limited, the service stops the current pass and waits 6 hours.
- **Audio only:** a video with no audio-only stream fails instead of being saved from a low quality combined stream.
- **Anonymous:** no cookies, accounts or PO tokens are used. Do not force a `player_client`, because some clients need a PO token and requests without one can get an IP blocked.

---

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (for local development) or Docker + Docker Compose (for containerised deployment)
- `ffmpeg` on `PATH` for local runs (the Docker image includes it). `deno` is installed by `uv sync`. The service refuses to start if either is missing.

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

### 1. Prepare local folders

Create the folders first, otherwise Docker creates them owned by root and the service cannot write to them:

```bash
mkdir -p audio data
```

The container runs as an unprivileged user, UID/GID 1000 by default. If your user is different, set `PUID` and `PGID` (see `id -u` and `id -g`).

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

### Keeping it working

YouTube changes often enough that a stale yt-dlp stops working, and the image only contains the versions in `uv.lock`. Upgrade yt-dlp and rebuild regularly, for example weekly from cron (requires `uv` on the host):

```bash
scripts/update.sh
```

If videos start failing with `This video is not available` or `Requested format is not available`, run this first.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `PLAYLIST_ID` | No | Hardcoded fallback | The YouTube playlist ID to monitor |
| `PYTHONUNBUFFERED` | No | `1` (set in compose) | Ensures logs stream immediately to the console |
| `PUID` / `PGID` | No | `1000` | User and group the container runs as; must be able to write to `audio/` and `data/` |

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
├── scripts/
│   └── update.sh                    # Upgrade yt-dlp and rebuild the container
├── audio/                           # Downloaded audio files (gitignored)
├── data/                            # Download history (gitignored)
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```
