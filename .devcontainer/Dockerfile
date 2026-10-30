FROM mcr.microsoft.com/devcontainers/python:3.13

# Install prerequisites for Homebrew (git, curl, ca-certificates)
RUN apt-get update && \
    apt-get install -y --no-install-recommends git curl ca-certificates && \
    apt-get clean

# Babashka — Clojure scripting tool installed via Homebrew for Agents Swarm
# Install as non-root vscode user (Homebrew refuses to run as root)
USER vscode
RUN /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" --no-tty \
    && eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"

# Install babashka
RUN eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)" && brew install borkdude/brew/babashka

# Install tmux
RUN eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)" && brew install tmux
USER root

# uv — fast Python package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Keeps Python from buffering stdout/stderr
ENV PYTHONUNBUFFERED=1

