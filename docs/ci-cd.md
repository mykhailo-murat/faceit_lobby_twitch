# GitHub Actions and VPS deployment

The [workflow](../.github/workflows/ci-cd.yml) checks pull requests targeting `main` and pushes to `main` or `codex/**`. A manual run tests the selected ref. Only a successful push to `main` can deploy. A merged pull request triggers that push. Direct pushes to `main` also qualify, so protect the branch if merges must be the only route.

The backend job runs Ruff and pytest. The extension job runs ESLint, Vitest, TypeScript and the production build. The Docker job builds the checked-out code with disposable credentials and runs the installer against a temporary database. The production job waits for all three. It never receives credentials from pull requests.

## 1. Prepare the server

Follow the [VPS guide](vps-deployment.md) first. Use a dedicated non-root deployment account with Docker access. Docker access is powerful, so use a separate key for this workflow and restrict it to the forced command below. Keep the application secrets and SQLite database on the server.

Install both scripts in the same absolute directory, for example `/srv/faceit`. Use the directory where the initial deployment ran, so the existing `faceit-lobby/.env` and data directory are reused.

```bash
cd /srv/faceit
chmod 700 deploy-vps.sh deploy-from-actions.sh
bash deploy-vps.sh --check
```

Before enabling production, set `PUBLIC_EBS_ORIGIN` in `faceit-lobby/.env` to the public HTTPS origin. The check must pass both locally and through the proxy. Open inbound HTTPS on the existing proxy and allow SSH on the chosen port from the runner. Keep the EBS port private. No new public application port is needed.

## 2. Create the deployment key

Generate a new Ed25519 key on a trusted workstation. For this unattended workflow, leave the passphrase empty. Never reuse a personal SSH key.

```bash
ssh-keygen -t ed25519 -f faceit-actions -C faceit-lobby-actions
```

On the VPS, append one line to the deployment account's `~/.ssh/authorized_keys`. Replace the example path and the last part with the **entire public key line** from `faceit-actions.pub`. Keep the existing authorized keys.

```text
restrict,command="/usr/bin/bash /srv/faceit/deploy-from-actions.sh" ssh-ed25519 AAAA... faceit-lobby-actions
```

The forced command accepts only `deploy <full SHA>`. It checks the commit against GitHub main before and after building. A stale run stops before changing the server. Keep these scripts outside the fetched application checkout. Update them manually on the VPS when installer behavior changes.

Verify the server host key via the VPS console or an already trusted SSH connection. For an Ed25519 host key, the public key is normally available at `/etc/ssh/ssh_host_ed25519_key.pub`. Construct a known_hosts line with the exact host and key type and public key. Use `[host]:port` for a nonstandard port. Do not create a trust record from an unverified key obtained during deployment.

```text
vps.example.org ssh-ed25519 AAAA...
[vps.example.org]:2222 ssh-ed25519 AAAA...
```

## 3. Configure GitHub

In **Settings → Environments**, create `production` and restrict deployments to `main`. Configure these environment values there:

| Type | Name | Value |
| --- | --- | --- |
| Variable | `VPS_HOST` | SSH hostname or IPv4 address, without a protocol |
| Variable | `VPS_USER` | Deployment account |
| Variable | `VPS_PORT` | SSH port, defaults to 22 |
| Secret | `VPS_SSH_KEY` | Complete private key file, including header and footer |
| Secret | `VPS_KNOWN_HOSTS` | Verified host key line for the configured endpoint |

In **Settings → Secrets and variables → Actions → Variables**, set the repository variable `VITE_EBS_ORIGIN` to the same HTTPS origin as `PUBLIC_EBS_ORIGIN`, without a trailing slash. This is a public frontend build setting. The workflow publishes a Twitch-ready ZIP as an artifact on main pushes when this value is set. Upload the ZIP to Twitch separately and follow its review process.

Set the repository variable `PRODUCTION_DEPLOY_ENABLED` to `true` only when ready. The next successful push to `main` will deploy. If the variable is missing or false, the production job is skipped. The workflow serializes production deployments.

## 4. Verify the first deployment

Check the GitHub Actions run, the commit SHA printed by the installer and the public `/health` endpoint. The installer verifies signed requests, webhook authentication, CORS and HTTPS through the configured proxy. A failure during deployment restores the previous local database and container. The first live Twitch login and FACEIT event must still be tested separately.

To pause automatic deployment, set `PRODUCTION_DEPLOY_ENABLED` to `false`. This does not stop a job already running. To roll back a released change, revert the offending commit through the normal review process and deploy the resulting main commit. Check migration compatibility before reverting schema changes.

## Local Docker test

For a disposable deployment, run `bash scripts/ci-smoke.sh` on Linux with Docker. It uses the current checkout and synthetic credentials. The [local Nginx example](../scripts/local-nginx.conf) is for a dedicated Docker network with the upstream alias `ebs`, not for an existing unrelated site. With `DOCKER_NETWORK=faceit-lobby-local` in the test configuration and the network already created, publish Nginx only on loopback. In PowerShell:

```powershell
$conf = (Resolve-Path scripts/local-nginx.conf).Path
docker run -d --name faceit-lobby-local-nginx --network faceit-lobby-local --publish 127.0.0.1:18062:80 --mount "type=bind,source=$conf,target=/etc/nginx/conf.d/default.conf,readonly" nginx:stable-alpine
curl.exe -i http://127.0.0.1:18062/health
```

[GitHub deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [OpenSSH authorized keys](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT)
