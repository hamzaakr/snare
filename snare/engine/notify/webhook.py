# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Generic webhook: POST JSON with `X-Snare-Signature: sha256=<hmac>`."""

import hashlib
import hmac

import httpx

from snare import json_codec
from snare.engine.notify.payload import AlertPayload
from snare.integrations.types import WebhookConfig

TIMEOUT_S = 10.0


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def send(cfg: WebhookConfig, payload: AlertPayload) -> None:
    body = json_codec.dumps(
        {"type": "alert.test" if payload.get("test") else "alert.created", "alert": payload}
    )
    headers = {"Content-Type": "application/json", "User-Agent": "snare-notifier/1", **cfg.headers}
    if cfg.secret is not None:
        headers["X-Snare-Signature"] = sign(cfg.secret.get_secret_value(), body)
    async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
        resp = await client.post(cfg.url, content=body, headers=headers)
        resp.raise_for_status()
