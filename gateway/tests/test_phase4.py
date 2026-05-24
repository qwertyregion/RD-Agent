from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.execution import OrderSide, OrderType
from app.services.execution_service import execution_service


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_execution_state() -> None:
    execution_service.paper._positions.clear()
    execution_service.paper._orders.clear()
    execution_service.risk.deactivate_kill_switch()
    yield
    execution_service.paper._positions.clear()
    execution_service.paper._orders.clear()
    execution_service.risk.deactivate_kill_switch()


@patch("app.services.execution_service.get_broker")
def test_tiger_paper_order(mock_get_broker, client: TestClient) -> None:
    mock_broker = AsyncMock()
    mock_broker.get_ticker.return_value = type("T", (), {"lastPrice": 195.0})()
    mock_get_broker.return_value = mock_broker

    response = client.post(
        "/api/v1/execution/orders",
        json={
            "symbol": "AAPL",
            "side": OrderSide.BUY.value,
            "order_type": OrderType.MARKET.value,
            "qty": 1,
            "broker": "tiger",
        },
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "paper"


def test_openbb_status(client: TestClient) -> None:
    response = client.get("/api/v1/openbb/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
