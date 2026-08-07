"""
Test Fixtures
--------------
Shared pytest fixtures used across the backend test suite.
"""

import pytest
import sys
import os

# Ensure the backend app is on the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../backend')))

from httpx import ASGITransport, AsyncClient
from app.main import create_app

@pytest.fixture(scope="session")
def app():
    """Create a fresh app instance for the test session."""
    return create_app()

@pytest.fixture
async def async_client(app):
    """Async HTTP test client — no real network calls."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
