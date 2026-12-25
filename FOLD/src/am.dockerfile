# am.dockerfile: Python 3.12 + Node 22 + sqlite3 for the Genesis Mesh / luna-6 stack. Build context: the repository root.
#
#   docker build -f FOLD/src/am.dockerfile -t chartui-am .
#   docker run --rm -it --network host -v "$PWD":/workspace chartui-am            # Linux; runs FOLD/src/am.sh
#   docker run --rm -it --network host -e GEMINI_FLASH_API_KEY chartui-am         # optional key, passed at RUN time from your shell
#
# The key is never an ARG or ENV here, so it cannot end up in an image layer or in `docker history`. Without it, luna-6 runs offline.
# The local GraphQL endpoint binds to 127.0.0.1 only (by design), so a published port (-p) cannot reach it: use --network host on Linux,
# or `docker exec` into the container. Docker Desktop on a Mac has no real host networking: use a Codespace or run without Docker there.
FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/workspace

RUN apt-get update \
 && apt-get install -y --no-install-recommends sqlite3 git ca-certificates bash \
 && rm -rf /var/lib/apt/lists/*

# Node 22 copied from the official image (no third-party install script)
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

COPY requirements-ci.txt /tmp/requirements-ci.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements-ci.txt && rm /tmp/requirements-ci.txt

RUN useradd --create-home --uid 1000 am && mkdir -p /workspace && chown am:am /workspace
USER am
WORKDIR /workspace

ENTRYPOINT ["bash", "FOLD/src/am.sh"]
