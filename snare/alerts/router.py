# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Alert routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from snare.alerts.schemas import AlertRead, AlertStats, AlertSummary, AlertUpdate
from snare.alerts.service import AlertService
from snare.auth.dependencies import WorkspaceEditor, WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.db.enums import AlertStatus, Severity
from snare.pagination import CursorPage, Pagination
from snare.privacy.service import redact

router = APIRouter(prefix="/workspaces/{workspace_id}/alerts", tags=["alerts"])


@router.get("")
async def alerts_list(
    role: WorkspaceRole,
    db: AsyncDBSession,
    page: Pagination,
    status: Annotated[list[AlertStatus] | None, Query()] = None,
    severity: Annotated[list[Severity] | None, Query()] = None,
    session_id: Annotated[uuid.UUID | None, Query()] = None,
    decoy_id: Annotated[uuid.UUID | None, Query()] = None,
) -> CursorPage[AlertRead]:
    out = await AlertService(db, role).list(page, status, severity, session_id, decoy_id)
    return await redact(db, role, out)


@router.get("/summary")
async def alerts_summary(
    role: WorkspaceRole,
    db: AsyncDBSession,
    status: Annotated[list[AlertStatus] | None, Query()] = None,
) -> AlertSummary:
    """Alert counts per severity for a status filter, across all pages."""
    return await AlertService(db, role).summary(status)


@router.get("/stats")
async def alerts_stats(
    role: WorkspaceRole,
    db: AsyncDBSession,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> AlertStats:
    """Triage feedback per rule (false-positive rate) and policy effect counts."""
    return await AlertService(db, role).stats(days)


@router.get("/{alert_id}")
async def alerts_get(role: WorkspaceRole, db: AsyncDBSession, alert_id: uuid.UUID) -> AlertRead:
    return await redact(db, role, await AlertService(db, role).get(alert_id))


@router.patch("/{alert_id}")
async def alerts_update(
    role: WorkspaceEditor, db: AsyncDBSession, alert_id: uuid.UUID, params: AlertUpdate
) -> AlertRead:
    """Change status; sets `acknowledged_by/at` or `resolved_at` accordingly."""
    return await redact(db, role, await AlertService(db, role).update(alert_id, params))
