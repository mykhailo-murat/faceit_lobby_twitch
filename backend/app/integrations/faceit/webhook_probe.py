"""Isolated receiver for recording real FACEIT webhook deliveries."""

import json
import secrets
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response

PROBE_DIR = Path(__file__).resolve().parents[4] / ".faceit-probe"
TOKEN_FILE = PROBE_DIR / "webhook-token.txt"
EVENT_LOG = PROBE_DIR / "webhook-events.jsonl"
TOKEN_HEADER = "X-Faceit-Webhook-Token"
MAX_BODY_BYTES = 1024 * 1024


def create_app() -> FastAPI:
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text(secrets.token_urlsafe(32), encoding="utf-8")
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    if not token:
        raise RuntimeError("The webhook token file is empty.")

    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.post("/faceit/webhook")
    async def receive(request: Request):
        supplied_token = request.headers.get(TOKEN_HEADER, "")
        if not secrets.compare_digest(supplied_token.encode(), token.encode()):
            raise HTTPException(status_code=401, detail="Invalid webhook token")

        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_BODY_BYTES:
                raise HTTPException(status_code=413, detail="Webhook body too large")
            body.extend(chunk)
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="Invalid JSON") from None
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Expected a JSON object")

        observation = {"received_at": datetime.now(UTC).isoformat(), "payload": payload}
        with EVENT_LOG.open("a", encoding="utf-8") as log:
            log.write(json.dumps(observation, ensure_ascii=False) + "\n")
        return Response(status_code=204)

    return app
