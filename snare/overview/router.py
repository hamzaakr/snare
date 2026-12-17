"""Overview route."""

from typing import Annotated

from fastapi import APIRouter, Query

from snare.auth.dependencies import WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.overview.schemas import OverviewRead, OverviewWindow
from snare.overview.service import OverviewService

router = APIRouter(prefix="/workspaces/{workspace_id}/overview", tags=["overview"])


@router.get("")
async def overview_get(
    role: WorkspaceRole,
    db: AsyncDBSession,
    window: Annotated[OverviewWindow, Query()] = OverviewWindow.D7,
) -> OverviewRead:
    return await OverviewService(db, role).get(window)
