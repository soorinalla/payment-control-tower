"""
Payment Control Tower - FastAPI Backend

Exposes REST endpoints for metrics, alerts, and system health,
plus a WebSocket endpoint that streams the AI-powered investigation
in real time as the Claude agent reasons through each incident.
"""
import logging
from contextlib import asynccontextmanager
from typing import Optional

import anthropic
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

import config
from agents.orchestrator import run_investigation
from data.synthetic import (
    get_active_alerts,
    get_change_requests,
    get_current_metrics,
    get_historical_metrics,
    get_kpi_summary,
    get_system_health,
)
from incidents.scenarios import INCIDENT_SCENARIOS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Single Anthropic client shared across requests
# Created at startup so we fail fast if the key is missing
anthropic_client: Optional[anthropic.Anthropic] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared resources at startup."""
    global anthropic_client
    if config.ANTHROPIC_API_KEY:
        anthropic_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        logger.info("Anthropic client initialized with model: %s", config.MODEL)
    else:
        logger.warning(
            "ANTHROPIC_API_KEY not set. Investigation will use fallback mode. "
            "Set key in backend/.env to enable full AI investigation."
        )
    yield
    # Cleanup (none needed for sync client)


app = FastAPI(
    title="Payment Control Tower API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/metrics/current")
async def get_metrics_current(scenario_id: Optional[int] = None):
    """Real-time payment metrics. scenario_id injects failure data."""
    return get_current_metrics(scenario_id=scenario_id)


@app.get("/api/metrics/historical")
async def get_metrics_historical(hours: int = 24):
    """Historical hourly metrics for charting (last N hours)."""
    return {"history": get_historical_metrics(hours=hours)}


@app.get("/api/alerts/active")
async def get_alerts_active(scenario_id: Optional[int] = None):
    """Active monitoring alerts for the current scenario."""
    return {"alerts": get_active_alerts(scenario_id=scenario_id)}


@app.get("/api/incidents/scenarios")
async def get_scenarios():
    """All available incident scenarios for the simulator panel."""
    # Omit the full remediation_steps and expected_root_cause from the list view
    # to keep the payload lean - the frontend only needs metadata here
    slim = []
    for s in INCIDENT_SCENARIOS:
        slim.append({
            "id": s["id"],
            "name": s["name"],
            "description": s["description"],
            "severity": s["severity"],
            "affected_systems": s["affected_systems"],
            "payment_types_affected": s["payment_types_affected"],
            "icon": s["icon"],
        })
    return {"scenarios": slim}


@app.get("/api/system-health")
async def get_health(scenario_id: Optional[int] = None):
    """Service health statuses (payment-gateway, mq-service, etc.)."""
    return {"health": get_system_health(scenario_id=scenario_id)}


@app.get("/api/change-requests")
async def get_changes(days: int = 7):
    """Recent change requests / deployments."""
    return {"changes": get_change_requests(days=days)}


@app.get("/api/kpis")
async def get_kpis(scenario_id: Optional[int] = None):
    """Top-level KPI numbers for dashboard header cards."""
    return get_kpi_summary(scenario_id=scenario_id)


@app.get("/health")
async def healthcheck():
    """Simple health probe for load balancers."""
    return {"status": "ok", "model": config.MODEL}


# ---------------------------------------------------------------------------
# WebSocket: AI Investigation Stream
# ---------------------------------------------------------------------------

@app.websocket("/ws/investigate/{scenario_id}")
async def investigate_websocket(websocket: WebSocket, scenario_id: int):
    """
    WebSocket endpoint that runs the full AI investigation for a scenario.

    The client connects, the server starts the Claude agent, and streams
    JSON messages as the agent collects evidence, performs 5-Why analysis,
    and generates remediation steps.

    If no ANTHROPIC_API_KEY is configured, sends an error message explaining
    the setup requirement rather than silently failing.
    """
    await websocket.accept()
    logger.info("Investigation started for scenario %d", scenario_id)

    try:
        if not anthropic_client:
            # API key not configured - send setup instructions
            import json
            await websocket.send_text(json.dumps({
                "type": "error",
                "error_type": "no_api_key",
                "message": (
                    "ANTHROPIC_API_KEY is not configured. "
                    "Copy backend/.env.example to backend/.env and add your Anthropic API key "
                    "to enable AI-powered investigation."
                ),
            }))
            return

        await run_investigation(
            scenario_id=scenario_id,
            websocket=websocket,
            anthropic_client=anthropic_client,
        )
    except WebSocketDisconnect:
        logger.info("Client disconnected during investigation of scenario %d", scenario_id)
    except Exception as exc:
        logger.exception("Unexpected error in investigation WebSocket")
        try:
            import json
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": f"Server error: {str(exc)}",
            }))
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
