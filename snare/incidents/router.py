# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Incident routes."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from snare.auth.dependencies import WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.incidents.schemas import IncidentDetail, IncidentKind, IncidentRead
from snare.incidents.service import IncidentService
from snare.pagination import CursorPage, Pagination
from snare.privacy.service import redact

router = APIRouter(prefix="/workspaces/{workspace_id}/incidents", tags=["incidents"])


@router.get("")
async def incidents_list(
    role: WorkspaceRole,
    db: AsyncDBSession,
    page: Pagination,
    since: Annotated[datetime | None, Query(description="last_seen_at >= since")] = None,
    kind: IncidentKind | None = None,
) -> CursorPage[IncidentRead]:
    """Operations and orphan high-severity alert groups, by `last_seen_at` desc."""
    return await redact(
        db, role, await IncidentService(db, role).list_incidents(page, since=since, kind=kind)
    )


@router.get("/{incident_id}")
async def incidents_get(
    role: WorkspaceRole, db: AsyncDBSession, incident_id: uuid.UUID
) -> IncidentDetail:
    """Incident with its sessions, alerts, events, decoys, IOCs, origins and graph."""
    return await redact(db, role, await IncidentService(db, role).get(incident_id))
