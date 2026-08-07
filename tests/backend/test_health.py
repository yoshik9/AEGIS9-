"""
Health Endpoint Tests
----------------------
Tests for GET /api/v1/health
"""

import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime, timezone
from app.schemas.health import ComponentHealth, HealthResponse

@pytest.mark.asyncio
async def test_health_returns_200(async_client):
    """Health endpoint should return 200 when all components are healthy."""
    mock_response = HealthResponse(
        status="ok",
        app_name="AEGIS",
        version="0.1.0",
        environment="development",
        timestamp=datetime.now(tz=timezone.utc),
        components=[ComponentHealth(name="database", status="ok", latency_ms=1.5)],
        uptime_seconds=10.0,
    )

    with patch("app.api.v1.routes.health.get_health", new=AsyncMock(return_value=mock_response)):
        response = await async_client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "AEGIS"


@pytest.mark.asyncio
async def test_health_returns_503_when_db_down(async_client):
    """Health endpoint should return 503 when a critical component is down."""
    mock_response = HealthResponse(
        status="down",
        app_name="AEGIS",
        version="0.1.0",
        environment="development",
        timestamp=datetime.now(tz=timezone.utc),
        components=[ComponentHealth(name="database", status="down", detail="Connection refused")],
    )

    with patch("app.api.v1.routes.health.get_health", new=AsyncMock(return_value=mock_response)):
        response = await async_client.get("/api/v1/health")

    assert response.status_code == 503
