# AgentNetwork daemon

This image installs the `anet` daemon from the official installer at build
time. The daemon exposes:

- REST API on `:3998` (default; configurable via `ANET_API_PORT`).
- libp2p ports (default `:4001`); update `docker-compose.yml` if your daemon
  uses different defaults.

Volume `anet_data` persists the local DID, ANS records, and the API token
that the API/MCP/worker containers read.

## On first run

The daemon writes `/var/anet-data/api_token`. The API container mounts the
same volume read-only and reads the token via `ANU_ANET_TOKEN_FILE`.

## When the public installer is unreachable

Override the entrypoint or copy a pre-built binary into the container:

```bash
docker compose run --rm -v ./anet-binary:/binary anet-daemon \
  sh -c "cp /binary/anet /usr/local/bin/anet && anet daemon"
```

Or switch the `image` field in `docker-compose.yml` to a published one once
AgentNetwork ships an official image.
