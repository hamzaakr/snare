# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Audit log route."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from snare.audit.schemas import AuditLogRead
from snare.audit.service import AuditService
from snare.auth.dependencies import WorkspaceAdmin
from snare.db.engine import AsyncDBSession
from snare.pagination import CursorPage, Pagination

router = APIRouter(prefix="/workspaces/{workspace_id}/audit-logs", tags=["audit"])


@router.get("")
async def audit_logs_list(
    role: WorkspaceAdmin,
    db: AsyncDBSession,
    page: Pagination,
    target_type: Annotated[str | None, Query()] = None,
    target_id: Annotated[uuid.UUID | None, Query()] = None,
) -> CursorPage[AuditLogRead]:
    return await AuditService(db, role).list(page, target_type, target_id)
