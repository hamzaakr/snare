# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Operation routes."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from snare.auth.dependencies import WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.operations.schemas import OperationDetail, OperationRead
from snare.operations.service import OperationService
from snare.pagination import CursorPage, Pagination
from snare.privacy.service import redact

router = APIRouter(prefix="/workspaces/{workspace_id}/operations", tags=["operations"])


@router.get("")
async def operations_list(
    role: WorkspaceRole,
    db: AsyncDBSession,
    page: Pagination,
    since: Annotated[datetime | None, Query(description="last_seen_at >= since")] = None,
) -> CursorPage[OperationRead]:
    """Operations ordered by `last_seen_at` desc; member sessions via
    `GET .../sessions?operation_id=`."""
    return await redact(
        db, role, await OperationService(db, role).list_operations(page, since=since)
    )


@router.get("/{operation_id}")
async def operations_get(
    role: WorkspaceRole, db: AsyncDBSession, operation_id: uuid.UUID
) -> OperationDetail:
    return await redact(db, role, await OperationService(db, role).get(operation_id))
