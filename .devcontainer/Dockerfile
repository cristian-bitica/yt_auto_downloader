FROM mcr.microsoft.com/devcontainers/python:3.13

# Install prerequisites for Homebrew (git, curl, ca-certificates)
RUN apt-get update && \
    apt-get install -y --no-install-recommends git curl ca-certificates && \
    apt-get clean

# Install as non-root vscode user (Homebrew refuses to run as root)
USER vscode
RUN /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" --no-tty \
    && eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"

USER root

# uv — fast Python package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Keeps Python from buffering stdout/stderr
ENV PYTHONUNBUFFERED=1

