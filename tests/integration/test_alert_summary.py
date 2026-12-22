# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Alert summary counts every matching alert, not just the first page the UI loads."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from snare.alerts.service import AlertService
from snare.auth.types import Role
from snare.db.enums import ActorType, AlertSource, AlertStatus, MemberRole, Severity
from snare.db.models import Alert, Organization, Sensor, Workspace

pytestmark = pytest.mark.anyio
NOW = datetime.now(UTC)


def _role(ws: uuid.UUID) -> Role:
    return Role(type=ActorType.USER, workspace_id=ws, member_role=MemberRole.VIEWER)


def _alert(ws: uuid.UUID, sev: Severity, st: AlertStatus, at: datetime) -> Alert:
    key = uuid.uuid4().hex[:8]
    return Alert(
        workspace_id=ws,
        rule_key=f"rule_{key}",
        source=AlertSource.RULE,
        dedup_key=key,
        title="Decoy touched",
        severity=sev,
        status=st,
        techniques=[],
        event_ids=[],
        created_at=at,
    )


async def test_summary_counts_past_the_first_page(db: AsyncSession, sensor: Sensor) -> None:
    ws = sensor.workspace_id
    # 70 open high alerts: more than the 50 the alerts page loads at once.
    for i in range(70):
        db.add(_alert(ws, Severity.HIGH, AlertStatus.OPEN, NOW - timedelta(minutes=i)))
    db.add(_alert(ws, Severity.CRITICAL, AlertStatus.OPEN, NOW - timedelta(days=2)))
    db.add(_alert(ws, Severity.CRITICAL, AlertStatus.ACKNOWLEDGED, NOW))
    db.add(_alert(ws, Severity.LOW, AlertStatus.RESOLVED, NOW - timedelta(days=5)))
    # Another workspace's alerts never leak into the counts.
    org = Organization(name="Other", slug=f"other-{uuid.uuid4().hex[:6]}")
    db.add(org)
    await db.flush()
    other = Workspace(organization_id=org.id, name="Other", slug="other")
    db.add(other)
    await db.flush()
    db.add(_alert(other.id, Severity.HIGH, AlertStatus.OPEN, NOW - timedelta(days=9)))
    await db.commit()

    svc = AlertService(db, _role(ws))

    active = await svc.summary([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED])
    assert active.by_severity[Severity.HIGH].total == 70
    assert active.by_severity[Severity.HIGH].open == 70
    assert active.by_severity[Severity.CRITICAL].total == 2
    assert active.by_severity[Severity.CRITICAL].open == 1
    assert active.by_severity[Severity.LOW].total == 0
    assert active.by_severity[Severity.MEDIUM].total == 0
    assert active.open == 71
    assert active.oldest_open_at is not None
    assert abs(active.oldest_open_at - (NOW - timedelta(days=2))) < timedelta(seconds=1)

    everything = await svc.summary(None)
    assert everything.by_severity[Severity.LOW].total == 1
    assert everything.by_severity[Severity.LOW].open == 0
    assert sum(c.total for c in everything.by_severity.values()) == 73

    resolved = await svc.summary([AlertStatus.RESOLVED])
    assert resolved.open == 0
    assert resolved.oldest_open_at is None
