"""
AEGIS — FastAPI Application Entry Point
----------------------------------------
This file creates and configures the FastAPI app instance.

Startup / shutdown lifecycle:
  - Logging is configured first (before anything else logs).
  - The database connection pool is created on startup and disposed on shutdown.

Middleware:
  - CORS — configured from settings.cors_origins
  - Request ID — injects a unique X-Request-ID header on every request
    so logs from a single request can be correlated across services.

Routing:
  - All v1 routes are mounted under /api/v1 via the v1_router.
  - Docs are available at /docs (Swagger) and /redoc.
"""

import sys
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

# Make the project root importable so `decision` and `ml` packages resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import v1_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.db.session import engine

settings = get_settings()

# ── Logging must be set up before creating the app so lifespan logs work ───────
setup_logging(log_level=settings.log_level, json_logs=settings.log_json)
logger = get_logger(__name__)


# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Everything before `yield` runs on startup; after `yield` runs on shutdown.
    """
    logger.info(
        "Starting %s v%s [%s]",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )

    # Warm up the ML Inference Service (loads model from disk once at startup)
    try:
        from ml.inference.service import MLInferenceService
        svc = MLInferenceService.get_instance()
        if svc.is_loaded:
            logger.info(
                "ML model warmed up: %s | Features: %d",
                svc.metadata.get("model_name", "Unknown"),
                svc.expected_features_count,
            )
        else:
            logger.warning("ML model could not be loaded; heuristic fallback will be used.")
    except Exception as exc:
        logger.warning("ML model warm-up skipped: %s", exc)

    # Initialize alert and decision services (no-op singletons)
    from app.services.alert_service import get_alert_service
    from app.services.decision_service import get_decision_service
    get_alert_service()
    get_decision_service()
    logger.info("Alert and Decision services initialized.")

    yield
    logger.info("Shutting down — disposing database connection pool")
    await engine.dispose()


# ── App factory ────────────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "**AEGIS** — AI-driven Explainable General Intelligence for System Observability.\n\n"
            "Real-time system telemetry collection, anomaly detection, and explainable AI insights."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ───────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Request ID middleware ──────────────────────────────────────────────────
    @app.middleware("http")
    async def add_request_id(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start_time = time.perf_counter()
        response: Response = await call_next(request)
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms}ms"
        logger.debug(
            "%s %s → %s  [%sms]",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={"request_id": request_id},
        )
        return response

    # ── Routes ─────────────────────────────────────────────────────────────────
    app.include_router(v1_router)

    # Root redirect — handy during development
    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": f"Welcome to {settings.app_name}. Visit /docs for the API."}

    return app


app = create_app()
