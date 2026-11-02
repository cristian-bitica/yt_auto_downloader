# First stage: acquire uv
FROM ghcr.io/astral-sh/uv:0.5.13 AS uv

# Final stage: python base image
FROM python:3.12-slim

# Copy uv from the first stage
COPY --from=uv /uv /uvx /bin/

# Set the working directory
WORKDIR /app

# Install ffmpeg (required by yt-dlp for audio post-processing / mp3 conversion)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Sync the locked runtime dependencies (including the deno binary yt-dlp uses
# to solve YouTube's JS challenges) into a virtual environment
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy only the application code, so nothing else on the host ends up in the image
COPY src ./src

# Run as an unprivileged user that owns only the data directories
RUN useradd --uid 1000 --no-create-home app \
    && mkdir -p audio data \
    && chown app:app audio data
USER app

# Add the virtual environment binaries to the PATH
ENV PATH="/app/.venv/bin:$PATH"

# Writable cache location for yt-dlp and deno, whichever UID the container runs as
ENV HOME=/tmp

# This unbuffered environment variable tells python to stream logs to console directly
ENV PYTHONUNBUFFERED=1

# Set the entrypoint to run the main script
# You can override the PLAYLIST_ID via docker run -e PLAYLIST_ID=...
CMD ["python", "src/main.py"]
