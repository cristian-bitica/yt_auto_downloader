# First stage: acquire uv
FROM ghcr.io/astral-sh/uv:latest AS uv

# Final stage: python base image
FROM python:3.12-slim

# Copy uv from the first stage
COPY --from=uv /uv /uvx /bin/

# Set the working directory
WORKDIR /app

# Install ffmpeg (required by yt-dlp for audio post-processing / mp3 conversion)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first
COPY pyproject.toml uv.lock ./

# Copy the rest of the project
# (Assuming .dockerignore prevents copying .venv, history, and audio files)
COPY . /app

# Sync the project dependencies into a virtual environment
RUN uv sync --frozen --no-dev

# Add the virtual environment binaries to the PATH
ENV PATH="/app/.venv/bin:$PATH"

# This unbuffered environment variable tells python to stream logs to console directly
ENV PYTHONUNBUFFERED=1

# Set the entrypoint to run the main script
# You can override the PLAYLIST_ID via docker run -e PLAYLIST_ID=...
CMD ["python", "src/main.py"]
