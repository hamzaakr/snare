"""Workspace attack graph route."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from snare.auth.dependencies import WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.engine.types import GraphPayload
from snare.graph.service import GraphService

router = APIRouter(prefix="/workspaces/{workspace_id}/graph", tags=["graph"])


@router.get("")
async def graph_get(
    role: WorkspaceRole,
    db: AsyncDBSession,
    since: Annotated[
        datetime | None, Query(description="Only sessions seen since; default 7 days.")
    ] = None,
) -> GraphPayload:
    return await GraphService(db, role).workspace_graph(since)
