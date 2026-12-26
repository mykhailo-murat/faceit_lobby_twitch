# FACEIT Lobby EBS on a Linux VPS

Use one local Docker Engine and one EBS container. The installer pulls the latest commit of [GitHub main](https://github.com/mykhailo-murat/faceit_lobby_twitch/tree/main) on every deployment. It builds the backend with Python 3.14 and the locked dependencies. The Twitch frontend is built and uploaded separately. See [GitHub Actions and SSH setup](ci-cd.md) for automatic backend updates.

## Requirements

- Linux, Bash, Python 3.9+ with the standard library, Git, GNU coreutils and a local Docker Engine with the Docker CLI.
- A user who can run Docker and write to the selected directory. Use the same account and directory for future updates.
- Internet access to GitHub, Docker Hub, GHCR and the Python package index. The EBS needs outbound access to FACEIT.
- A public HTTPS domain and an existing reverse proxy for hosted Twitch testing. The EBS port stays on loopback.

## 1. Copy the installer

From your local PowerShell terminal, replace the login, host and directory with your own values. Use an existing writable directory.

```powershell
scp .\scripts\deploy-vps.sh user@vps.example.org:/srv/apps/deploy-vps.sh
ssh user@vps.example.org
```

On the VPS:

```bash
cd /srv/apps
python3 --version
git --version
docker info --format '{{.OSType}}'
bash deploy-vps.sh
```

The first run prints `SETUP`. It creates `faceit-lobby/.env.example` and a private `faceit-lobby/.env`. It generates two independent random secrets and chooses port 8000 or the first free port in 18000–18099. No service starts in this step.

## 2. Fill in the configuration

```bash
nano faceit-lobby/.env
```

Use one `KEY=value` per line, with no quotes, spaces or inline comments. Never paste the file into a chat or commit it.

| Key | Value |
| --- | --- |
| `TWITCH_EXTENSION_SECRET` | The active Base64 Key from the Twitch Extension settings. Use the extension secret, not the client ID. |
| `FACEIT_API_KEY` | The server-side FACEIT Data API key. |
| `FACEIT_LOBBY_CORS_ORIGINS` | Exact browser origins allowed to call the EBS, separated by commas. Use the origin of the extension iframe in Hosted Test or the local frontend origin. No wildcard, path or trailing slash. |
| `FACEIT_LOBBY_PREVIEW_SECRET` | Generated once by the installer. Keep it stable. |
| `FACEIT_LOBBY_WEBHOOK_TOKEN` | Generated once. Put the same value in the FACEIT webhook header. |
| `HOST_PORT` | Selected loopback port. On the first deployment, the installer will select a replacement if another process has taken it. |
| `PUBLIC_EBS_ORIGIN` | Optional. Set to your HTTPS origin, without a path or trailing slash, after configuring the reverse proxy. |
| `FACEIT_TEST_NICKNAME` | Optional. A known player with a linked CS2 account for a read-only live API test. |

For an existing containerized reverse proxy, the optional `DOCKER_NETWORK` setting names a dedicated user-defined Docker bridge network. Attach the proxy to that same network and route to `ebs:8000`. Use a dedicated network for this installation. The EBS retains its loopback binding. The [local Nginx example](../scripts/local-nginx.conf) refreshes the backend address after replacement. For a host-level proxy, leave this setting empty.

The installer sets the database URL to `sqlite:////data/faceit_lobby.sqlite3`. The host directory `faceit-lobby/data` persists across container replacements. The installer never sources the configuration as shell code.

## 3. Deploy, update and check

```bash
bash deploy-vps.sh
bash deploy-vps.sh --check
```

The deployment builds a new image before stopping any previous instance. Configure public HTTPS after the first local deployment, before enabling automation. It backs up the supplied configuration and the stopped SQLite directory, applies migrations and checks the revision against the current head. The new container uses `unless-stopped` and binds to `127.0.0.1` only.

Run the first command again to apply changes to the server settings or pull a newer commit. Updates briefly interrupt the EBS. A failed migration or smoke test, including the configured public HTTPS check, triggers restoration of the previous database and container. The previous container keeps its own original environment. The file on disk still contains your edits. Check the error, correct the file and retry. The script retains backups under `faceit-lobby/backups`. They contain secrets and channel data. Monitor disk usage and store backups privately.

Use `--check` to run the checks without cloning, building, migrating or restarting. It checks the live configuration against the file and tests local HTTP, CORS, signed reads for a synthetic channel, cross-channel rejection and webhook authentication. The test event is ignored by the application. With `FACEIT_TEST_NICKNAME` it also checks a live profile lookup. With `PUBLIC_EBS_ORIGIN` it checks HTTPS, CORS and unauthenticated rejection via the reverse proxy.

- `SETUP` means the configuration needs values.
- `OK` means the indicated checks passed. `SKIP` identifies optional checks that were not configured.
- `ERROR` or `FAIL` means a command or check failed. Inspect the output and the container logs. A standalone `--check` never modifies the running container.

```bash
docker ps --filter name=faceit-lobby
docker logs --tail 80 CONTAINER_NAME
```

## 4. Connect the reverse proxy, FACEIT and Twitch

Use the upstream printed by the installer. For example, add a separate site to an existing Caddy configuration and replace the domain and port. The DNS record must point to this VPS.

```caddyfile
lobby.example.org {
    reverse_proxy 127.0.0.1:18000
}
```

Keep the existing proxy configuration for other applications. Use HTTPS and forward the original paths, query strings, authorization headers and request bodies. Set `PUBLIC_EBS_ORIGIN=https://lobby.example.org` in the private file and rerun `bash deploy-vps.sh --check`.

In FACEIT App Studio, use a User webhook subscription for the selected player IDs. Configure `https://lobby.example.org/api/v1/matches/faceit/webhook` and the header `X-Faceit-Webhook-Token`. Select the creation, configuring, ready, finished, cancelled and aborted match events.

In the Twitch console, allow the public EBS domain for URL fetching. On a development machine with Node.js 24 and npm, build the extension from the same revision:

```powershell
npm --prefix extension ci
$env:VITE_EBS_ORIGIN = 'https://lobby.example.org'
npm --prefix extension run build
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Compress-Archive -Path .\extension\dist\* -DestinationPath "faceit-lobby-$(Get-Date -Format yyyyMMdd-HHmmss).zip"
```

Upload the ZIP while the version is in Local Test and switch to Hosted Test. Use `viewer.html`, `mobile.html` and `config.html` as the entry pages. Add the broadcaster and viewers to the Testing Account Allowlist. The final acceptance check requires a real Twitch login, a linked profile and a new match for an enrolled FACEIT player. A synthetic JWT only verifies the local signing path.

[Project configuration](../CLAUDE.md) · [Twitch EBS](https://dev.twitch.tv/docs/extensions/building/backend/) · [Twitch lifecycle](https://dev.twitch.tv/docs/extensions/managing/lifecycle-management/) · [FACEIT webhooks](https://docs.faceit.com/docs/webhooks/)
