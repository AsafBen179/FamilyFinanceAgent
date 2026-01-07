"""Tests for API endpoints."""
import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from app.main import app


class TestRootEndpoint:
    """Tests for root endpoint."""

    def test_root_returns_info(self):
        """Test root endpoint returns app info."""
        with TestClient(app) as client:
            response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "FamilyFinanceAgent"
        assert data["version"] == "3.1.0"
        assert "webhook" in data["endpoints"]


class TestWebhookEndpoint:
    """Tests for webhook endpoint."""

    @pytest.fixture
    def webhook_payload(self):
        """Sample webhook payload matching actual WhatsApp format."""
        return {
            "event": "message",
            "payload": {
                "id": "msg123",
                "from": "120363423521805954@g.us",
                "to": "bot@c.us",
                "body": "spent 50 on pizza",
                "timestamp": 1234567890,
                "fromMe": False,
                "isGroupMsg": True,
                "author": "user123@c.us"
            }
        }

    @pytest.mark.asyncio
    async def test_webhook_processes_message(self, webhook_payload):
        """Test webhook processes incoming message."""
        with patch('app.api.webhook.message_processor.process', new_callable=AsyncMock) as mock:
            mock.return_value = {"status": "processed", "response": "Recorded"}

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post("/webhook/whatsapp", json=webhook_payload)

        assert response.status_code == 200
        mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_webhook_ignores_non_message_events(self):
        """Test webhook ignores non-message events."""
        payload = {
            "event": "connection",
            "payload": {}
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post("/webhook/whatsapp", json=payload)

        assert response.status_code == 200
        assert response.json()["status"] == "ignored"

    @pytest.mark.asyncio
    async def test_webhook_empty_body_ignored(self):
        """Test webhook handles empty message body."""
        payload = {
            "event": "message",
            "payload": {
                "id": "msg123",
                "from": "test@g.us",
                "to": "bot@c.us",
                "body": "",
                "timestamp": 1234567890,
                "fromMe": False,
                "isGroupMsg": False
            }
        }

        with patch('app.api.webhook.message_processor.process', new_callable=AsyncMock) as mock:
            mock.return_value = {"status": "ignored", "reason": "empty"}

            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post("/webhook/whatsapp", json=payload)

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_webhook_invalid_payload(self):
        """Test webhook handles invalid payload."""
        payload = {"invalid": "data"}

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post("/webhook/whatsapp", json=payload)

        assert response.status_code == 200
        assert response.json()["status"] == "error"


class TestToolRegistry:
    """Tests for tool registry."""

    def test_all_tools_have_required_fields(self):
        """Test all tools have required schema fields."""
        from app.tools.registry import TOOLS

        for tool in TOOLS:
            assert tool["type"] == "function"
            assert "function" in tool
            func = tool["function"]
            assert "name" in func
            assert "description" in func
            assert "parameters" in func
            assert func["parameters"]["type"] == "object"

    def test_expense_categories_consistent(self):
        """Test expense category enums are consistent across tools."""
        from app.tools.registry import TOOLS

        categories = None
        for tool in TOOLS:
            func = tool["function"]
            props = func["parameters"].get("properties", {})
            if "category" in props and "enum" in props["category"]:
                if categories is None:
                    categories = set(props["category"]["enum"])
                else:
                    # All tools should use same category list
                    assert set(props["category"]["enum"]) == categories
