# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Alembic environment (async, asyncpg). URL from `SNARE__DB_URI`."""

import asyncio
import re
from collections.abc import MutableMapping
from logging.config import fileConfig
from typing import Any

import alembic_postgresql_enum  # noqa: F401  (registers enum autogenerate support)
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from snare import config as snare_config
from snare.db.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Partitions of `events` are managed at runtime (`snare.db.partitions`), not by models.
_EVENT_PARTITION = re.compile(r"^events_(default|p\d{6})$")


def include_name(name: str | None, type_: str, parent_names: MutableMapping[Any, Any]) -> bool:
    if type_ == "table":
        return not (name and _EVENT_PARTITION.match(name))
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=snare_config.SNARE__DB_URI,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(snare_config.SNARE__DB_URI)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
