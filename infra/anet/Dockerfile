# AgentNetwork daemon container.
#
# Day-0 strategy: at build time, attempt to install the official anet binary
# from agentnetwork.org.cn. If that endpoint is unreachable from the build
# host, the image still builds — the daemon must then be supplied at runtime
# via a volume mount or a separately-built image (override the entrypoint).
#
# Once Nous/AgentNetwork publishes a stable Docker image, switch this file
# to a thin FROM clause:
#     FROM agentnetwork/anet:1.1.10
# and remove the install step.

FROM debian:bookworm-slim AS base

ARG ANET_INSTALL_URL=https://agentnetwork.org.cn/install.sh

ENV DEBIAN_FRONTEND=noninteractive \
    AGENTNETWORK_DATA_DIR=/var/anet-data \
    PATH="/usr/local/bin:/root/.local/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        tini \
        wget \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/anet-data \
    && (curl -fsSL "${ANET_INSTALL_URL}" | sh \
        || (echo "WARN: anet installer unreachable at build time."; \
            echo "     The container will exit on start unless an"; \
            echo "     'anet' binary is mounted into /usr/local/bin/.")) \
    && (command -v anet && anet --version) || true

EXPOSE 3998 4001

VOLUME ["/var/anet-data"]

# tini reaps zombies and forwards signals correctly to anet daemon.
ENTRYPOINT ["/usr/bin/tini", "--"]

# Pass through env via shell so AGENTNETWORK_DATA_DIR is honored.
CMD ["sh", "-c", "anet daemon --api-host 0.0.0.0 --api-port ${ANET_API_PORT:-3998} --data-dir ${AGENTNETWORK_DATA_DIR:-/var/anet-data}"]
