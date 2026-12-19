# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Event API schemas."""

import uuid
from datetime import datetime

from snare.db.enums import EventAction, Protocol
from snare.engine.types import EventFingerprint
from snare.events.types import EventRequest
from snare.schemas import WorkspaceResourceRead


class EventRead(WorkspaceResourceRead):
    decoy_id: uuid.UUID | None
    sensor_id: uuid.UUID | None
    """Null when the reporting sensor was deleted."""
    session_id: uuid.UUID | None
    occurred_at: datetime
    received_at: datetime
    protocol: Protocol
    action: EventAction
    src_ip: str
    src_port: int | None
    user_agent: str | None
    canary_id: str | None
    credential_used: str | None
    instruction_canary: str | None
    fingerprint: EventFingerprint
    request: EventRequest
    response_code: int | None
    latency_ms: int | None
    canary_hit: bool
    instruction_canary_hit: bool
