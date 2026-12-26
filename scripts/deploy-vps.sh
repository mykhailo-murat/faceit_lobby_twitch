#!/usr/bin/env bash
# Standalone installer for the FACEIT Lobby Twitch backend on a Linux VPS.
set -euo pipefail
if ! command -v python3 >/dev/null; then
    echo "ERROR: Install Python 3.9+ for the deployment helper." >&2
    exit 1
fi
exec python3 - "$@" <<'PYTHON'
import argparse
import base64
import datetime
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = "https://github.com/mykhailo-murat/faceit_lobby_twitch.git"
ROOT = Path.cwd() / "faceit-lobby"
ENV = ROOT / ".env"
DATA = ROOT / "data"
BACKUPS = ROOT / "backups"
INSTANCE = hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:12]
NAME = "faceit-lobby-" + INSTANCE
LABEL = "org.faceit-lobby.installation"
DATABASE = "sqlite:////data/faceit_lobby.sqlite3"
WEBHOOK = "/api/v1/matches/faceit/webhook"
STATS = "/api/v1/channels/0/historical-team-stats"
REQUIRED = ("TWITCH_EXTENSION_SECRET", "FACEIT_API_KEY", "FACEIT_LOBBY_PREVIEW_SECRET",
            "FACEIT_LOBBY_WEBHOOK_TOKEN", "FACEIT_LOBBY_CORS_ORIGINS")
OPTIONAL = ("PUBLIC_EBS_ORIGIN", "FACEIT_TEST_NICKNAME", "DOCKER_NETWORK")
DOCKERFILE = """FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.10.10 /uv /bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/pyproject.toml backend/uv.lock backend/alembic.ini ./
COPY backend/app ./app
COPY backend/migrations ./migrations
RUN uv sync --locked --no-dev --no-editable && chmod -R a+rX /app
ENV PATH="/app/.venv/bin:$PATH"
CMD ["python", "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
"""

# Run inside the container so that no signing keys or tokens appear in command arguments.
PROBE = r"""
import base64, hashlib, json, os, sys, time, urllib.error, urllib.request
import jwt

# Check the live configuration without printing credentials.
keys, expected = json.loads(sys.argv[2])
actual = hashlib.sha256(json.dumps([os.getenv(k) for k in keys]).encode()).hexdigest()
if actual != expected:
    raise SystemExit("FAIL: running container does not match .env; redeploy to apply changes")

def request(path, expected, headers=None, body=None):
    req = urllib.request.Request("http://127.0.0.1:8000" + path, body, headers or {})
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            status, data = response.status, response.read()
    except urllib.error.HTTPError as exc:
        status, data = exc.code, exc.read()
    if status != expected:
        raise SystemExit(f"FAIL {path}: HTTP {status}, expected {expected}")
    return json.loads(data) if data else None

def signed(role):
    token = jwt.encode({"channel_id": "0", "role": role, "exp": int(time.time()) + 60},
                       base64.b64decode(os.environ["TWITCH_EXTENSION_SECRET"]), algorithm="HS256")
    return {"Authorization": "Bearer " + token}

path = "/api/v1/channels/0/"
if request(path + "faceit-link", 200, signed("broadcaster")) != {"link": None}:
    raise SystemExit("FAIL: unexpected test channel state")
request(path + "match-roster", 200, signed("viewer"))
request(path + "historical-team-stats", 200, signed("viewer"))
request("/api/v1/channels/1/historical-team-stats", 403, signed("viewer"))
print("OK: channel link, roster, statistics and channel isolation (synthetic JWT)")
# An unknown event is ignored after authentication and creates no match or receipt.
request("/api/v1/matches/faceit/webhook", 204,
        {"X-Faceit-Webhook-Token": os.environ["FACEIT_LOBBY_WEBHOOK_TOKEN"],
         "Content-Type": "application/json"}, b'{"event":"deployment_check"}')
print("OK: authenticated webhook endpoint (ignored test event)")
if sys.argv[1]:
    import asyncio, httpx
    from app.integrations.faceit.client import FaceitClient, ProviderError
    async def check_player():
        async with httpx.AsyncClient() as client:
            return await FaceitClient(client, os.environ["FACEIT_API_KEY"]).lookup(sys.argv[1])
    try:
        profile = asyncio.run(check_player())
    except ProviderError as exc:
        raise SystemExit("FAIL: FACEIT profile lookup: " + str(exc))
    if not profile.cs2_eligible:
        raise SystemExit("FAIL: test FACEIT profile has no linked CS2 account")
    print("OK: FACEIT Data API profile lookup")
else:
    print("SKIP: live FACEIT lookup (set FACEIT_TEST_NICKNAME)")
"""


def run(*args, capture=False, stdin=None):
    result = subprocess.run(args, text=True, input=stdin,
                            stdout=subprocess.PIPE if capture else None)
    if result.returncode:
        raise RuntimeError(f"{args[0]} {args[1]} failed (exit {result.returncode})")
    return result.stdout.strip() if capture else None


def docker(*args, **kwargs):
    return run("docker", *args, **kwargs)


def port_available(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
        return True


def free_port():
    for port in (8000, *range(18000, 18100)):
        if port_available(port):
            return port
    raise RuntimeError("No free loopback port at 8000 or 18000–18099")


def prepare():
    example = """# Fill in the empty values. Use raw values without quotes or spaces.
TWITCH_EXTENSION_SECRET=
FACEIT_API_KEY=
FACEIT_LOBBY_CORS_ORIGINS=
# Generated once, kept across deployments.
FACEIT_LOBBY_PREVIEW_SECRET=
FACEIT_LOBBY_WEBHOOK_TOKEN=
# Optional HTTPS reverse proxy and read-only FACEIT profile test.
PUBLIC_EBS_ORIGIN=
FACEIT_TEST_NICKNAME=
# Optional existing Docker network for a containerized reverse proxy.
DOCKER_NETWORK=
HOST_PORT=
"""
    with (ROOT / ".env.example").open("x", encoding="utf-8") as file:
        file.write(example)
    config = example
    for key in ("FACEIT_LOBBY_PREVIEW_SECRET", "FACEIT_LOBBY_WEBHOOK_TOKEN"):
        config = config.replace(key + "=", key + "=" + secrets.token_urlsafe(48))
    config = config.replace("HOST_PORT=", "HOST_PORT=" + str(free_port()))
    with ENV.open("x", encoding="utf-8") as file:
        file.write(config)
    print(f"SETUP: edit {ENV} and rerun the same command.")
    print("Selected loopback port:", config.split("HOST_PORT=")[-1].strip())
    print("Required: TWITCH_EXTENSION_SECRET, FACEIT_API_KEY, FACEIT_LOBBY_CORS_ORIGINS")
    print("Two independent secrets have been generated. No container started yet.")


def validate_origin(value, https_only=False):
    parsed = urllib.parse.urlsplit(value)
    if (not parsed.hostname or parsed.username or parsed.password or parsed.path
            or parsed.query or parsed.fragment or "*" in value or parsed.port == 0
            or (parsed.scheme != "https" and not (
                not https_only and parsed.scheme == "http"
                and parsed.hostname in ("localhost", "127.0.0.1", "::1")))):
        raise RuntimeError("Use exact origins without paths or trailing slashes")


def load_config():
    if ENV.is_symlink() or not ENV.is_file():
        raise RuntimeError("Expected a regular .env file in the installation directory")
    ENV.chmod(0o600)
    config = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if (not sep or key in config or key not in REQUIRED + OPTIONAL + ("HOST_PORT",)
                or any(c.isspace() or c in "\"'\x00" for c in value)):
            raise RuntimeError("Invalid .env entry. Use one KEY=value per line without quotes.")
        config[key] = value
    missing = [key for key in REQUIRED + ("HOST_PORT",) if not config.get(key)]
    if missing:
        raise RuntimeError("Fill in .env: " + ", ".join(missing))
    try:
        twitch = base64.b64decode(config["TWITCH_EXTENSION_SECRET"], validate=True)
    except ValueError:
        raise RuntimeError("TWITCH_EXTENSION_SECRET must be the Twitch Base64 key") from None
    if not twitch:
        raise RuntimeError("Empty Twitch key")
    for key in ("FACEIT_LOBBY_PREVIEW_SECRET", "FACEIT_LOBBY_WEBHOOK_TOKEN"):
        if len(config[key].encode()) < 32:
            raise RuntimeError(f"{key} requires at least 32 bytes")
    credentials = [config[k].encode() for k in REQUIRED if k != "FACEIT_LOBBY_CORS_ORIGINS"]
    if len(set(credentials + [twitch])) != len(credentials) + 1:
        raise RuntimeError("Use separate credentials for Twitch, FACEIT, previews and webhooks")
    for origin in config["FACEIT_LOBBY_CORS_ORIGINS"].split(","):
        validate_origin(origin)
    if config.get("PUBLIC_EBS_ORIGIN"):
        validate_origin(config["PUBLIC_EBS_ORIGIN"], https_only=True)
    if config.get("DOCKER_NETWORK") and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", config["DOCKER_NETWORK"]):
        raise RuntimeError("Invalid Docker network name")
    port = config["HOST_PORT"]
    if not port.isascii() or not port.isdigit() or not 1024 <= int(port) <= 65535:
        raise RuntimeError("HOST_PORT must be between 1024 and 65535")
    return config


def current_container():
    ids = docker("container", "ls", "-aq", "--filter", f"name=^/{NAME}$", capture=True)
    if not ids:
        return None
    if len(ids.splitlines()) != 1:
        raise RuntimeError("Ambiguous container name")
    owner = docker("inspect", "--format", '{{index .Config.Labels "' + LABEL + '"}}',
                   NAME, capture=True)
    if owner != INSTANCE:
        raise RuntimeError(f"Container {NAME} belongs to another installation")
    return ids


def check_http(origin, config):
    # Do not forward credentials to a proxy or follow redirects.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def request(path, expected, method="GET", headers=None):
        req = urllib.request.Request(origin + path, method=method, headers=headers or {})
        try:
            with client.open(req, timeout=8) as response:
                status, body, response_headers = response.status, response.read(4096), response.headers
        except urllib.error.HTTPError as exc:
            status, body, response_headers = exc.code, b"", exc.headers
        if status != expected:
            raise RuntimeError(f"{origin}{path}: HTTP {status}, expected {expected}")
        return body, response_headers

    if json.loads(request("/health", 200)[0]) != {"status": "ok"}:
        raise RuntimeError("Unexpected health response")
    request(STATS, 401)
    request(WEBHOOK, 401, "POST")
    for site in config["FACEIT_LOBBY_CORS_ORIGINS"].split(","):
        headers = request(STATS, 200, "OPTIONS", {
            "Origin": site, "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        })[1]
        if headers.get("Access-Control-Allow-Origin") != site:
            raise RuntimeError("CORS did not allow a configured origin")
    print(f"OK: {origin} /health, unauthenticated access denied, CORS")


def check_local(config):
    origin = "http://127.0.0.1:" + config["HOST_PORT"]
    for attempt in range(30):
        if docker("inspect", "-f", "{{.State.Running}}", NAME, capture=True) != "true":
            raise RuntimeError("EBS container is not running")
        try:
            check_http(origin, config)
            break
        except (urllib.error.URLError, ConnectionError):
            if attempt == 29:
                raise RuntimeError("EBS did not become reachable on the configured port") from None
            time.sleep(1)
    digest = hashlib.sha256(json.dumps([config[key] for key in REQUIRED]).encode()).hexdigest()
    docker("exec", "-i", NAME, "python", "-", config.get("FACEIT_TEST_NICKNAME", ""),
           json.dumps([REQUIRED, digest]), stdin=PROBE)


def check_public(config):
    if config.get("PUBLIC_EBS_ORIGIN"):
        check_http(config["PUBLIC_EBS_ORIGIN"], config)
        print("Webhook:", config["PUBLIC_EBS_ORIGIN"] + WEBHOOK)
    else:
        print("SKIP: public HTTPS (set PUBLIC_EBS_ORIGIN after configuring the reverse proxy)")
    print("Manual checks: Twitch authorization and actual FACEIT event delivery.")


def build(expected, checkout):
    with tempfile.TemporaryDirectory(prefix="faceit-build-", dir=ROOT) as tmp:
        context = Path(tmp) / "context"
        context.mkdir()
        if checkout:
            source = checkout
        else:
            source = Path(tmp) / "src"
            run("git", "clone", "--depth=1", "--single-branch", "--branch", "main", REPO, str(source))
        revision = run("git", "-C", str(source), "rev-parse", "HEAD", capture=True)
        if expected and revision != expected:
            raise RuntimeError("The tested revision is no longer the tip of main. Refusing deployment.")
        # Keep the build context separate from secrets, SQLite and other VPS projects.
        for name in ("app", "migrations", "alembic.ini", "pyproject.toml", "uv.lock"):
            src = source / "backend" / name
            dst = context / "backend" / name
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                dst.parent.mkdir(exist_ok=True)
                shutil.copy2(src, dst)
        (context / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
        image = f"{NAME}:{revision[:12]}"
        print("Building", "local checkout" if checkout else "main", "at", revision)
        docker("build", "--pull", "--tag", image, str(context))
        if expected:
            upstream = run("git", "ls-remote", "--exit-code", REPO, "refs/heads/main", capture=True)
            if upstream.split()[0] != expected:
                raise RuntimeError("main changed during the build. Waiting for the newer CI run.")
        return image


def private_dir(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise RuntimeError(f"Expected a private directory: {path}")
    path.mkdir(mode=0o700, exist_ok=True)
    path.chmod(0o700)


def deploy(config, previous, expected, checkout):
    port = int(config["HOST_PORT"])
    if not previous and not port_available(port):
        new_port = free_port()
        print(f"Port {port} is occupied. Switching to {new_port}.")
        contents = ENV.read_text(encoding="utf-8")
        lines = contents.splitlines(keepends=True)
        updated = "".join(f"HOST_PORT={new_port}\n" if line.startswith("HOST_PORT=") else line
                          for line in lines)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ROOT, delete=False) as file:
            file.write(updated)
        os.replace(file.name, ENV)
        config["HOST_PORT"] = str(new_port)
        port = new_port
    if "," in str(DATA):
        raise RuntimeError("Choose an installation path without commas")
    private_dir(BACKUPS)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = BACKUPS / stamp
    private_dir(backup)
    shutil.copy2(ENV, backup / ".env")
    image = build(expected, checkout)
    rootless = "rootless" in docker("info", "--format", "{{json .SecurityOptions}}", capture=True)
    uid = 0 if rootless else (os.getuid() or 65532)
    gid = 0 if rootless else (os.getgid() or 65532)
    if DATA.is_symlink() or (DATA.exists() and not DATA.is_dir()):
        raise RuntimeError("Invalid data directory")
    if not DATA.exists():
        if previous:
            raise RuntimeError("Existing deployment has no data directory")
        DATA.mkdir(mode=0o700)
        if os.getuid() == 0 and not rootless:
            os.chown(DATA, uid, gid)
    if any(child.is_symlink() or not child.is_file() for child in DATA.iterdir()):
        raise RuntimeError("Only regular SQLite files are allowed in the data directory")
    args = ["--user", f"{uid}:{gid}", "--env-file", str(ENV),
            "--env", "FACEIT_LOBBY_DATABASE_URL=" + DATABASE,
            "--mount", f"type=bind,source={DATA},target=/data",
            "--label", f"{LABEL}={INSTANCE}", "--security-opt", "no-new-privileges",
            "--cap-drop", "ALL"]
    if config.get("DOCKER_NETWORK"):
        network = config["DOCKER_NETWORK"]
        if docker("network", "inspect", "-f", "{{.Driver}}", network, capture=True) != "bridge":
            raise RuntimeError("Use an existing user-defined bridge network for the reverse proxy")
        if network == "bridge":
            raise RuntimeError("The default Docker bridge does not provide service discovery")
        args.extend(["--network", network, "--network-alias", "ebs"])
    old_name = NAME + "-previous-" + stamp
    stopped = renamed = ready = False
    candidate = None
    try:
        if previous:
            docker("stop", "--timeout", "30", previous)
            stopped = True
            docker("rename", previous, old_name)
            renamed = True
        # Copy the entire stopped SQLite directory, including any WAL files.
        backup_data = backup / "data"
        run("cp", "-a", str(DATA), str(backup_data))
        ready = True
        print("Backup:", backup)
        if not port_available(port):
            raise RuntimeError(f"Port {port} is not available")
        docker("run", "--rm", *args, image, "python", "-m", "alembic", "-c",
               "alembic.ini", "upgrade", "head")
        docker("run", "--rm", *args, image, "python", "-m", "alembic", "-c",
               "alembic.ini", "current", "--check-heads")
        candidate = docker("create", "--name", NAME, "--restart", "unless-stopped",
                           "--publish", f"127.0.0.1:{port}:8000", *args, image, capture=True)
        docker("start", candidate)
        check_local(config)
        check_public(config)
    except BaseException:
        print("FAIL: deployment interrupted. Restoring the previous local state.", file=sys.stderr)
        if candidate:
            docker("rm", "-f", candidate)
        if ready:
            DATA.rename(backup / "failed-data")
            run("cp", "-a", str(backup_data), str(DATA))
        if renamed:
            docker("rename", previous, NAME)
        if stopped:
            docker("start", previous)
        raise
    if previous:
        docker("rm", previous)
    print(f"OK: {NAME} deployed from {image}")
    print(f"Reverse proxy upstream: http://127.0.0.1:{port}")


def main():
    parser = argparse.ArgumentParser(description="Deploy FACEIT Lobby EBS from GitHub main.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check the running EBS without updating it")
    mode.add_argument("--revision", help="Deploy only this tested commit if it is still the tip of main")
    mode.add_argument("--source", type=Path, help="Build a local checkout in an isolated CI test directory")
    options = parser.parse_args()
    if options.revision and not re.fullmatch(r"[0-9a-f]{40}", options.revision):
        parser.error("--revision requires a full lowercase Git SHA")
    if options.source:
        options.source = options.source.resolve(strict=True)
        if not (options.source / "backend" / "uv.lock").is_file():
            raise RuntimeError("Expected a repository checkout for --source")
    os.umask(0o077)
    if not sys.platform.startswith("linux") or sys.version_info < (3, 9):
        raise RuntimeError("Use Linux with Python 3.9 or newer")
    private_dir(ROOT)
    with (ROOT / ".deploy.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another deployment is in progress") from None
        if not ENV.exists() and not (options.check or options.revision):
            if ENV.is_symlink() or (ROOT / ".env.example").exists() or DATA.exists():
                raise RuntimeError("Missing .env. Restore your configuration before deploying.")
            prepare()
            return
        config = load_config()
        if options.revision and not config.get("PUBLIC_EBS_ORIGIN"):
            raise RuntimeError("Set PUBLIC_EBS_ORIGIN for a production deployment")
        if not shutil.which("docker"):
            raise RuntimeError("Install Docker Engine and its CLI first")
        if os.environ.get("DOCKER_HOST", "").startswith(("ssh://", "tcp://")):
            raise RuntimeError("The Docker daemon must run on this VPS")
        if docker("info", "--format", "{{.OSType}}", capture=True) != "linux":
            raise RuntimeError("Docker must run Linux containers")
        previous = current_container()
        if options.check:
            if not previous:
                raise RuntimeError("No deployed container in this directory")
            if config.get("DOCKER_NETWORK"):
                networks = docker("inspect", "-f", "{{json .NetworkSettings.Networks}}", previous, capture=True)
                if config["DOCKER_NETWORK"] not in json.loads(networks):
                    raise RuntimeError("Redeploy to apply DOCKER_NETWORK")
            check_local(config)
            check_public(config)
        else:
            if not shutil.which("git"):
                raise RuntimeError("Install Git first")
            deploy(config, previous, options.revision, options.source)
        print("OK: all configured checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as exc:
        print("ERROR:", str(exc) or "Interrupted", file=sys.stderr)
        sys.exit(1)
PYTHON
