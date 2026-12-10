# Docker assets

The image serves the web UI and API on port `8000`. Compose runs it locally;
the Azure deployment workflow publishes the same image to Azure Container Registry.

## Files

| File | Purpose |
| --- | --- |
| `Containerfile` | Container build definition |
| `Containerfile.dockerignore` | Build-context exclusions (BuildKit per-Dockerfile ignore) |
| `compose.yaml` | App and Redis; no host ports |
| `compose.override.yaml` | Local developer override (hot-reload, host port mappings) |

## Usage

```bash
# Preferred (Taskfile wrapper)
task docker:up

# Direct invocation (what the task runs)
docker build -f docker/Containerfile -t ekko:local .
docker compose -f docker/compose.yaml -f docker/compose.override.yaml up
```

The image is built separately because Kiri can fail to load images built by
`docker compose up --build`. The app container is stateless and runs with a
read-only root filesystem; only a `/tmp` tmpfs is writable.

TLS and ingress are terminated by Azure Container Apps in production; the
container itself only serves HTTP on port `8000`.

Host ports are declared in `compose.override.yaml` so the base file
stays safer for CI and non-local runtime scenarios. The local port binds to
`127.0.0.1`, not every host interface.

## Runtime configuration

Compose reads optional root `.env` then `.env.local`; the latter wins.
Container-specific values override those files: bind to `0.0.0.0:8000`,
disable desktop audio capture, log to stdout/stderr, and use the Redis service.
Provider credentials and model deployments remain runtime environment values;
see [`.env.example`](../.env.example). Never pass credentials as build arguments.

The image does not trust arbitrary forwarded headers. Configure a restricted
proxy-trust boundary explicitly when deploying behind a gateway.
LiteLLM uses its bundled model-cost map (`LITELLM_LOCAL_MODEL_COST_MAP=True`)
to avoid downloading pricing data during container startup.

Use [Kiri](https://github.com/libracoder/kiri) or another compatible container
engine; Docker Desktop is not required.

On Windows, Kiri publishes ports inside its WSL 2 VM. With default NAT
networking, `127.0.0.1:8000` on Windows is refused. Enable
[mirrored networking](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking)
in `%UserProfile%\.wslconfig`, then run `wsl --shutdown` and `kiri start`:

```ini
[wsl2]
networkingMode=mirrored
```

Without mirrored mode, publish on all VM interfaces (`"8000:8000"`) and browse to
the address printed by `wsl -d kiri hostname -I`.

## Build context

Build from the repository root. The build-context allowlist includes the
backend source and frontend build inputs, not local `.env` files.
