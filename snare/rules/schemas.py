"""Detection rule API schemas."""

import uuid

from snare.db.enums import RuleScope, Severity
from snare.engine.types import RuleDefinition
from snare.schemas import ResourceRead, Schema


class RuleRead(ResourceRead):
    workspace_id: uuid.UUID | None
    """Null for built-in rules."""
    key: str
    name: str
    description: str
    severity: Severity
    enabled: bool
    scope: RuleScope
    techniques: list[str]
    definition: RuleDefinition
    is_builtin: bool
    """True for a built-in rule not overridden in this workspace."""


class RuleUpdate(Schema):
    """Patching a built-in rule creates/updates the workspace override with the same key."""

    enabled: bool | None = None
    severity: Severity | None = None
