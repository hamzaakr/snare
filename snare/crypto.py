# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Fernet helpers for secrets at rest (`SNARE__ENCRYPTION_KEY`)."""

from functools import cache

from cryptography.fernet import Fernet, InvalidToken

from snare import config


@cache
def _fernet() -> Fernet:
    return Fernet(config.encryption_key().encode())


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(token: str) -> str:
    """Decrypt a Fernet token; raises `ValueError` if invalid."""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Invalid encrypted value") from exc
