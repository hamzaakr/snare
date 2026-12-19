# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Sensor domain types."""

from datetime import datetime

from pydantic import BaseModel

from snare.schemas import Schema


class SensorMetadata(Schema):
    """Stored in `sensors.metadata`, refreshed from heartbeats."""

    hostname: str | None = None
    started_at: datetime | None = None
    queue_depth: int = 0
    dropped_events: int = 0
    config_version: str | None = None
