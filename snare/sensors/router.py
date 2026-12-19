# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Sensor routes (control-plane side; sensor-facing routes are in `snare.ingest`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from snare.auth.dependencies import WorkspaceAdmin, WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.db.enums import SensorKind, SensorStatus
from snare.pagination import CursorPage, Pagination
from snare.sensors.schemas import SensorCreate, SensorEnrolled, SensorRead
from snare.sensors.service import SensorService

router = APIRouter(prefix="/workspaces/{workspace_id}/sensors", tags=["sensors"])


@router.get("")
async def sensors_list(
    role: WorkspaceRole,
    db: AsyncDBSession,
    page: Pagination,
    kind: Annotated[SensorKind | None, Query()] = None,
    status: Annotated[SensorStatus | None, Query()] = None,
) -> CursorPage[SensorRead]:
    return await SensorService(db, role).list(page, kind, status)


@router.post("", status_code=status.HTTP_201_CREATED)
async def sensors_create(role: WorkspaceAdmin, db: AsyncDBSession, params: SensorCreate) -> SensorEnrolled:
    """Enroll a sensor; returns its `ds_` token once."""
    return await SensorService(db, role).create(params)


@router.get("/{sensor_id}")
async def sensors_get(role: WorkspaceRole, db: AsyncDBSession, sensor_id: uuid.UUID) -> SensorRead:
    return await SensorService(db, role).get(sensor_id)


@router.delete("/{sensor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def sensors_delete(role: WorkspaceAdmin, db: AsyncDBSession, sensor_id: uuid.UUID) -> None:
    """Delete a sensor and revoke its token. Its events are kept as evidence; decoys bound
    to it become unbound until rebound to another sensor."""
    await SensorService(db, role).delete(sensor_id)
