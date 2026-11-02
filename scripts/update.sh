#!/usr/bin/env bash
# Upgrades the YouTube-facing dependencies and rebuilds the container. YouTube
# changes often enough that a stale yt-dlp stops working, so run this regularly.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

uv lock --upgrade-package yt-dlp --upgrade-package yt-dlp-ejs --upgrade-package deno
docker compose build --pull
docker compose up -d
