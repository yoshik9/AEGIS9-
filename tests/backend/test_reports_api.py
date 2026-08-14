"""
Reports API Integration Tests
==============================
Tests for:
  GET /api/v1/reports/files
  GET /api/v1/reports/prediction-history
  GET /api/v1/reports/model-comparison
  GET /api/v1/reports/best-model
"""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture(scope="module")
def app():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    from app.main import create_app
    return create_app()


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_list_report_files(client: AsyncClient):
    response = await client.get("/api/v1/reports/files")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["files"]) == 3
    file_ids = [f["id"] for f in data["files"]]
    assert "prediction-history" in file_ids
    assert "model-comparison" in file_ids
    assert "best-model" in file_ids


@pytest.mark.asyncio
async def test_get_prediction_history(client: AsyncClient):
    response = await client.get("/api/v1/reports/prediction-history?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "records" in data
    assert len(data["records"]) <= 10
    if data["records"]:
        record = data["records"][0]
        assert "telemetry_id" in record
        assert "prediction" in record
        assert "confidence" in record
        assert "severity" in record
        assert "operational_summary" in record


@pytest.mark.asyncio
async def test_get_prediction_history_msl_filter(client: AsyncClient):
    response = await client.get("/api/v1/reports/prediction-history?mission=MSL&limit=5")
    assert response.status_code == 200
    data = response.json()
    for record in data["records"]:
        assert record["mission"] == "MSL"


@pytest.mark.asyncio
async def test_get_prediction_history_smap_filter(client: AsyncClient):
    response = await client.get("/api/v1/reports/prediction-history?mission=SMAP&limit=5")
    assert response.status_code == 200
    data = response.json()
    for record in data["records"]:
        assert record["mission"] == "SMAP"


@pytest.mark.asyncio
async def test_get_model_comparison(client: AsyncClient):
    response = await client.get("/api/v1/reports/model-comparison")
    assert response.status_code == 200
    data = response.json()
    assert "total_models_evaluated" in data
    assert data["total_models_evaluated"] == 6
    assert "rankings" in data
    assert len(data["rankings"]) == 6
    # Verify top ranked model is RandomForest for SMAP
    top_model = data["rankings"][0]
    assert top_model["model"] == "RandomForest"
    assert top_model["mission"] == "SMAP"


@pytest.mark.asyncio
async def test_get_best_model(client: AsyncClient):
    response = await client.get("/api/v1/reports/best-model")
    assert response.status_code == 200
    data = response.json()
    assert data["model_name"] == "RandomForest"
    assert data["mission"] == "SMAP"
    assert "composite_score" in data
    assert "accuracy" in data
    assert "f1_score" in data
    assert "roc_auc" in data
