# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Hamza A.
"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute
from loguru import logger
from pydantic import BaseModel

from snare import config
from snare.agents.router import router as agents_router
from snare.ai_findings.router import router as ai_findings_router
from snare.alerts.router import router as alerts_router
from snare.analytics.router import router as analytics_router
from snare.api_keys.router import router as api_keys_router
from snare.audit.router import router as audit_router
from snare.auth.router import router as auth_router
from snare.connectors.router import router as connectors_router
from snare.db.engine import dispose_engine, get_async_session_context_manager
from snare.decoys.router import catalog_router as decoy_types_router
from snare.decoys.router import router as decoys_router
from snare.dns.router import router as dns_settings_router
from snare.events.router import router as events_router
from snare.feeds.router import router as feeds_router
from snare.graph.router import router as graph_router
from snare.honeynet.router import router as honeynet_router
from snare.incidents.router import router as incidents_router
from snare.ingest.router import router as ingest_router
from snare.integrations.router import router as integrations_router
from snare.iocs.router import router as iocs_router
from snare.iocs.router import taxii_router
from snare.known_actors.router import precision_router
from snare.known_actors.router import router as known_actors_router
from snare.lab.router import calibration_router as lab_calibration_router
from snare.lab.router import router as lab_runs_router
from snare.lab.router import scenarios_router as lab_scenarios_router
from snare.lab.service import seed_scenarios
from snare.lures.router import router as lure_settings_router
from snare.operations.router import router as operations_router
from snare.organizations.router import router as organizations_router
from snare.overview.router import router as overview_router
from snare.privacy.router import router as privacy_router
from snare.rules.router import router as rules_router
from snare.sensors.router import router as sensors_router
from snare.sessions.router import router as sessions_router
from snare.threat_map.router import router as threat_map_router
from snare.workspaces.router import router as workspaces_router

API_PREFIX = "/api/v1"
INGEST_PREFIX = "/ingest/v1"


class HealthResponse(BaseModel):
    status: str = "ok"


def _operation_id(route: APIRoute) -> str:
    """Operation id = endpoint function name (e.g. `decoys_list`)."""
    return route.name


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    config.validate_required_secrets()
    try:
        async with get_async_session_context_manager() as session:
            await seed_scenarios(session)
    except Exception as exc:
        logger.warning("Lab scenario seed failed: {}", exc)
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Snare API",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=_operation_id,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.SNARE__CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api = APIRouter(prefix=API_PREFIX)
    for router in (
        auth_router,
        organizations_router,
        workspaces_router,
        api_keys_router,
        sensors_router,
        decoy_types_router,
        decoys_router,
        events_router,
        sessions_router,
        operations_router,
        incidents_router,
        threat_map_router,
        honeynet_router,
        graph_router,
        alerts_router,
        rules_router,
        known_actors_router,
        precision_router,
        ai_findings_router,
        integrations_router,
        lab_scenarios_router,
        lab_runs_router,
        lab_calibration_router,
        overview_router,
        audit_router,
        agents_router,
        iocs_router,
        feeds_router,
        connectors_router,
        lure_settings_router,
        dns_settings_router,
        analytics_router,
        privacy_router,
    ):
        api.include_router(router)
    app.include_router(api)
    app.include_router(ingest_router, prefix=INGEST_PREFIX)
    app.include_router(taxii_router)

    @app.get("/health", tags=["health"], operation_id="health_get")
    async def health_get() -> HealthResponse:
        return HealthResponse()

    @app.get(
        "/api/health", tags=["health"], operation_id="health_get_proxied", include_in_schema=False
    )
    async def health_get_proxied() -> HealthResponse:
        return HealthResponse()

    return app
