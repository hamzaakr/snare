# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Overview route."""

from typing import Annotated

from fastapi import APIRouter, Query

from snare.auth.dependencies import WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.overview.schemas import OverviewRead, OverviewWindow
from snare.overview.service import OverviewService
from snare.privacy.service import redact

router = APIRouter(prefix="/workspaces/{workspace_id}/overview", tags=["overview"])


@router.get("")
async def overview_get(
    role: WorkspaceRole,
    db: AsyncDBSession,
    window: Annotated[OverviewWindow, Query()] = OverviewWindow.D7,
) -> OverviewRead:
    return await redact(db, role, await OverviewService(db, role).get(window))
