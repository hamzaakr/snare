# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Connector routes: catalog, configured connectors and their actions."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from snare.auth.dependencies import WorkspaceAdmin, WorkspaceRole
from snare.connectors.schemas import (
    ConnectorActionDecision,
    ConnectorActionRead,
    ConnectorCreate,
    ConnectorKind,
    ConnectorRead,
    ConnectorUpdate,
)
from snare.connectors.service import ConnectorService
from snare.db.engine import AsyncDBSession
from snare.db.enums import ConnectorActionStatus

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["connectors"])


@router.get("/connectors/catalog")
async def connectors_catalog(_role: WorkspaceRole) -> list[ConnectorKind]:
    """Installed connector kinds (built-in and `snare.connectors` plugins)."""
    return ConnectorService.catalog()


@router.get("/connectors")
async def connectors_list(role: WorkspaceRole, db: AsyncDBSession) -> list[ConnectorRead]:
    return await ConnectorService(db, role).list_all()


@router.post("/connectors", status_code=status.HTTP_201_CREATED)
async def connectors_create(
    role: WorkspaceAdmin, db: AsyncDBSession, params: ConnectorCreate
) -> ConnectorRead:
    """Add a connector. Share/respond start in `dry_run`; `auto` needs the workspace
    allowlist. Only alerts raised after this call trigger actions."""
    return await ConnectorService(db, role).create(params)


@router.patch("/connectors/{connector_id}")
async def connectors_update(
    role: WorkspaceAdmin, db: AsyncDBSession, connector_id: uuid.UUID, params: ConnectorUpdate
) -> ConnectorRead:
    return await ConnectorService(db, role).update(connector_id, params)


@router.delete("/connectors/{connector_id}", status_code=status.HTTP_204_NO_CONTENT)
async def connectors_delete(
    role: WorkspaceAdmin, db: AsyncDBSession, connector_id: uuid.UUID
) -> None:
    """Delete the connector with its cached enrichments and action history."""
    await ConnectorService(db, role).delete(connector_id)


@router.get("/connector-actions")
async def connector_actions_list(
    role: WorkspaceRole,
    db: AsyncDBSession,
    status: Annotated[list[ConnectorActionStatus] | None, Query()] = None,
) -> list[ConnectorActionRead]:
    """Latest 200 actions, newest first."""
    return await ConnectorService(db, role).actions(status)


@router.post("/connector-actions/{action_id}/decision")
async def connector_actions_decide(
    role: WorkspaceAdmin, db: AsyncDBSession, action_id: uuid.UUID, params: ConnectorActionDecision
) -> ConnectorActionRead:
    """Approve (or retry a failed) action, or reject it. Executed on the worker's next sweep."""
    return await ConnectorService(db, role).decide(action_id, params)
