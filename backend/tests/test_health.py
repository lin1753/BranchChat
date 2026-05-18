"""Tests for health endpoint."""

import pytest


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_returns_ok(self, client):
        """Test health endpoint returns 200 and status ok."""
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"data": {"status": "ok"}}

    def test_health_content_type(self, client):
        """Test health endpoint returns JSON."""
        response = client.get("/health")

        assert response.headers["content-type"] == "application/json"
