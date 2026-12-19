# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""JSON helpers on the standard library (no native extension).

Output matches what the code relied on before: compact UTF-8 bytes, optional
sorted keys, and datetimes, dates, UUIDs, enums and sets serialized as JSON.
"""

from __future__ import annotations

import enum
import json
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

JSONDecodeError = json.JSONDecodeError


def _default(obj: Any) -> Any:
    if isinstance(obj, (datetime, date, time)):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, enum.Enum):
        return obj.value
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (set, frozenset, tuple)):
        return list(obj)
    raise TypeError(f"Type is not JSON serializable: {type(obj).__name__}")


def dumps(obj: Any, *, sort_keys: bool = False, indent: int | None = None) -> bytes:
    """Serialize to UTF-8 JSON bytes (compact unless `indent` is set)."""
    separators = (",", ": ") if indent is not None else (",", ":")
    return json.dumps(
        obj,
        default=_default,
        ensure_ascii=False,
        sort_keys=sort_keys,
        indent=indent,
        separators=separators,
        allow_nan=False,
    ).encode()


def loads(data: str | bytes | bytearray) -> Any:
    return json.loads(data)
