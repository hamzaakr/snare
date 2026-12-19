# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""DNS canary settings routes."""

from fastapi import APIRouter

from snare.auth.dependencies import WorkspaceAdmin, WorkspaceRole
from snare.db.engine import AsyncDBSession
from snare.dns.service import DnsSettingsService
from snare.dns.types import DnsSettings

router = APIRouter(prefix="/workspaces/{workspace_id}/dns-settings", tags=["dns"])


@router.get("")
async def dns_settings_get(role: WorkspaceRole, db: AsyncDBSession) -> DnsSettings:
    """The workspace's decoy zone (empty = DNS canaries off)."""
    return await DnsSettingsService(db, role).get()


@router.put("")
async def dns_settings_put(
    role: WorkspaceAdmin, db: AsyncDBSession, params: DnsSettings
) -> DnsSettings:
    """Set the decoy zone. New artifacts embed `<canary_id>.<zone>`; `dns` sensors pick the
    zone up on their next config pull."""
    return await DnsSettingsService(db, role).put(params)
