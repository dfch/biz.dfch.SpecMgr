# syntax=docker/dockerfile:1
#
# The Claude Code image of the agent-test harness (feat-277, Task 210.100).
#
# Built by `run.py --build-image` (tag `specmgr-agent-test:local`); the same
# image runs the Claude Code container and the egress proxy sidecar.
#
# The container runs as `--user 0:0 --cap-drop ALL`. Root without
# capabilities cannot read another user's files, so everything is installed
# readable for all under /usr/local and /opt, and HOME is root's own
# directory. No secret is in this image: the Claude token only ever reaches
# a running container through `--env-file`.
#
# The Python patch version is pinned to the one the CI pins for the `specmgr docs`
# drift check (3.13.13, `.github/workflows/ci.yml`): the generated API pages embed
# docstrings of the standard library (e.g. of `str`), which differ between patch
# versions, so the `cli` area's `specmgr docs` + `git status` step needs it.
FROM python:3.13.13-slim

ARG CLAUDE_CODE_VERSION=stable
ARG FASTEMBED_VERSION=0.9.1
ARG FASTEMBED_MODEL=BAAI/bge-small-en-v1.5

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git ripgrep \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

# Claude Code: the native installer writes below $HOME; the one binary is
# copied to /usr/local/bin with mode 755 and the install home is removed.
RUN export HOME=/tmp/claude-install \
 && mkdir -p "$HOME" \
 && curl -fsSL https://claude.ai/install.sh | bash -s "$CLAUDE_CODE_VERSION" \
 && install -m 0755 "$(readlink -f "$HOME/.local/bin/claude")" /usr/local/bin/claude \
 && rm -rf "$HOME" \
 && claude --version

# The fastembed model, downloaded once into a cache that is read-only at run
# time (no write bit; root without CAP_DAC_OVERRIDE obeys the mode bits).
RUN uv venv -q /tmp/fastembed-venv \
 && uv pip install -q --python /tmp/fastembed-venv/bin/python "fastembed==${FASTEMBED_VERSION}" \
 && /tmp/fastembed-venv/bin/python -c "import sys; from fastembed import TextEmbedding; list(TextEmbedding(sys.argv[1], cache_dir='/opt/fastembed-cache').embed(['ready']))" "${FASTEMBED_MODEL}" \
 && rm -rf /tmp/fastembed-venv /root/.cache /tmp/* \
 && chmod -R a+rX,a-w /opt/fastembed-cache

ENV HOME=/root \
    CLAUDE_CONFIG_DIR=/root/.claude \
    FASTEMBED_CACHE_PATH=/opt/fastembed-cache \
    DISABLE_AUTOUPDATER=1 \
    UV_PYTHON_DOWNLOADS=never

RUN mkdir -p /root/.claude /run-dir

WORKDIR /run-dir
CMD ["sleep", "infinity"]
