# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Alert service."""

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select

from snare.alerts.schemas import (
    AlertRead,
    AlertStats,
    AlertSummary,
    AlertUpdate,
    RuleTriageStats,
    SeverityCount,
)
from snare.audit.service import record
from snare.db.enums import AlertStatus, Severity
from snare.db.models import Alert
from snare.pagination import CursorPage, CursorParams
from snare.paging import paginate
from snare.service import BaseWorkspaceService


class AlertService(BaseWorkspaceService):
    service_name = "alerts"

    async def summary(self, statuses: list[AlertStatus] | None) -> AlertSummary:
        stmt = select(
            Alert.severity,
            func.count(),
            func.count().filter(Alert.status == AlertStatus.OPEN),
            func.min(Alert.created_at).filter(Alert.status == AlertStatus.OPEN),
        ).where(Alert.workspace_id == self.workspace_id)
        if statuses:
            stmt = stmt.where(Alert.status.in_(statuses))
        rows = (await self.session.execute(stmt.group_by(Alert.severity))).all()
        by = {s: SeverityCount(total=0, open=0) for s in Severity}
        oldest: datetime | None = None
        for sev, total, n_open, first_open in rows:
            by[sev] = SeverityCount(total=total, open=n_open)
            if first_open is not None and (oldest is None or first_open < oldest):
                oldest = first_open
        return AlertSummary(
            by_severity=by, open=sum(c.open for c in by.values()), oldest_open_at=oldest
        )

    async def list(
        self,
        params: CursorParams,
        statuses: list[AlertStatus] | None,
        severities: list[Severity] | None,
        session_id: uuid.UUID | None,
        decoy_id: uuid.UUID | None,
    ) -> CursorPage[AlertRead]:
        stmt = select(Alert).where(Alert.workspace_id == self.workspace_id)
        if statuses:
            stmt = stmt.where(Alert.status.in_(statuses))
        if severities:
            stmt = stmt.where(Alert.severity.in_(severities))
        if session_id:
            stmt = stmt.where(Alert.session_id == session_id)
        if decoy_id:
            stmt = stmt.where(Alert.decoy_id == decoy_id)
        rows, nxt = await paginate(
            self.session, stmt, ts_col=Alert.created_at, id_col=Alert.id, params=params
        )
        return CursorPage(items=[AlertRead.model_validate(r) for r in rows], next_cursor=nxt)

    async def stats(self, days: int) -> AlertStats:
        since = datetime.now(UTC) - timedelta(days=days)
        scope = (Alert.workspace_id == self.workspace_id, Alert.created_at >= since)
        rows = (
            await self.session.execute(
                select(Alert.rule_key, Alert.status, func.count())
                .where(*scope)
                .group_by(Alert.rule_key, Alert.status)
            )
        ).all()
        counts: dict[str, dict[AlertStatus, int]] = defaultdict(dict)
        for key, st, n in rows:
            counts[key][st] = n
        rules: list[RuleTriageStats] = []
        for key, by in counts.items():
            fp, resolved = by.get(AlertStatus.FALSE_POSITIVE, 0), by.get(AlertStatus.RESOLVED, 0)
            rules.append(
                RuleTriageStats(
                    rule_key=key,
                    total=sum(by.values()),
                    open=by.get(AlertStatus.OPEN, 0),
                    acknowledged=by.get(AlertStatus.ACKNOWLEDGED, 0),
                    resolved=resolved,
                    false_positive=fp,
                    suppressed=by.get(AlertStatus.SUPPRESSED, 0),
                    false_positive_rate=round(fp / (fp + resolved), 3) if fp + resolved else None,
                )
            )
        rules.sort(key=lambda r: (-r.total, r.rule_key))
        policies = (
            await self.session.execute(
                select(Alert.policy, func.count())
                .where(*scope, Alert.policy.is_not(None))
                .group_by(Alert.policy)
            )
        ).all()
        return AlertStats(
            days=days, rules=rules, by_policy={p: n for p, n in policies if p is not None}
        )

    async def _row(self, alert_id: uuid.UUID) -> Alert:
        row = await self.session.scalar(
            select(Alert).where(Alert.id == alert_id, Alert.workspace_id == self.workspace_id)
        )
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
        return row

    async def get(self, alert_id: uuid.UUID) -> AlertRead:
        return AlertRead.model_validate(await self._row(alert_id))

    async def update(self, alert_id: uuid.UUID, params: AlertUpdate) -> AlertRead:
        row = await self._row(alert_id)
        now = datetime.now(UTC)
        row.status = params.status
        if params.status is AlertStatus.ACKNOWLEDGED:
            row.acknowledged_by = self.role.user_id
            row.acknowledged_at = now
            row.resolved_at = None
        elif params.status in (AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE):
            if row.acknowledged_at is None:
                row.acknowledged_by = self.role.user_id
                row.acknowledged_at = now
            row.resolved_at = now
        else:  # reopened
            row.resolved_at = None
        await record(
            self.session, self.role, "alert.update", "alert", row.id,
            meta={"status": params.status.value},
        )  # fmt: skip
        await self.session.commit()
        await self.session.refresh(row)
        return AlertRead.model_validate(row)
