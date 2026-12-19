# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""Auth service: register, login, me."""

from fastapi import HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from snare import config
from snare.audit.service import record
from snare.auth.schemas import (
    AuthTokenResponse,
    LoginRequest,
    MembershipRead,
    MeRead,
    RegisterRequest,
    UserRead,
    WorkspaceSummary,
)
from snare.auth.security import create_access_token, hash_password, verify_password
from snare.auth.types import Role
from snare.db.enums import ActorType, MemberRole
from snare.db.models import Membership, Organization, User, Workspace
from snare.organizations.service import slugify, unique_org_slug
from snare.service import BaseService
from snare.workspaces.service import create_workspace_row


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        config.SNARE__SESSION_COOKIE_NAME,
        token,
        max_age=config.SNARE__JWT_TTL_SECONDS,
        httponly=True,
        secure=config.SNARE__COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(config.SNARE__SESSION_COOKIE_NAME, path="/")


class AuthService(BaseService):
    service_name = "auth"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    def _token_response(self, user: User, response: Response) -> AuthTokenResponse:
        token, expires_at = create_access_token(user.id)
        set_session_cookie(response, token)
        return AuthTokenResponse(
            user=UserRead.model_validate(user), access_token=token, expires_at=expires_at
        )

    async def register(self, params: RegisterRequest, response: Response) -> AuthTokenResponse:
        if not config.SNARE__ALLOW_REGISTRATION:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Registration disabled")
        email = params.email.lower()
        if await self.session.scalar(select(User.id).where(User.email == email)):
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
        # First user becomes superuser? No: plain user. Keep simple.
        user = User(email=email, hashed_password=hash_password(params.password), name=params.name)
        self.session.add(user)
        await self.session.flush()
        org_name = params.organization_name or f"{params.name}'s org"
        org = Organization(
            name=org_name, slug=await unique_org_slug(self.session, slugify(org_name))
        )
        self.session.add(org)
        await self.session.flush()
        self.session.add(Membership(user_id=user.id, organization_id=org.id, role=MemberRole.OWNER))
        ws = await create_workspace_row(self.session, org.id, "Default", "default")
        role = Role(type=ActorType.USER, user_id=user.id, organization_id=org.id)
        await record(
            self.session, role, "user.register", "user", user.id,
            workspace_id=ws.id, organization_id=org.id,
        )  # fmt: skip
        user.last_login_at = func.now()  # type: ignore[assignment]
        await self.session.commit()
        await self.session.refresh(user)
        return self._token_response(user, response)

    async def login(self, params: LoginRequest, response: Response) -> AuthTokenResponse:
        user = await self.session.scalar(select(User).where(User.email == params.email.lower()))
        if user is None or not verify_password(params.password, user.hashed_password):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
        user.last_login_at = func.now()  # type: ignore[assignment]
        await self.session.commit()
        await self.session.refresh(user)
        return self._token_response(user, response)

    async def me(self, user: User) -> MeRead:
        rows = (
            await self.session.execute(
                select(Membership, Organization)
                .join(Organization, Organization.id == Membership.organization_id)
                .where(Membership.user_id == user.id)
                .order_by(Organization.created_at)
            )
        ).all()
        org_ids = [o.id for _, o in rows]
        wss = (
            await self.session.scalars(
                select(Workspace)
                .where(Workspace.organization_id.in_(org_ids))
                .order_by(Workspace.created_at)
            )
        ).all()
        return MeRead(
            user=UserRead.model_validate(user),
            memberships=[
                MembershipRead(
                    organization_id=o.id,
                    organization_name=o.name,
                    organization_slug=o.slug,
                    role=m.role,
                )
                for m, o in rows
            ],
            workspaces=[WorkspaceSummary.model_validate(w, from_attributes=True) for w in wss],
        )
