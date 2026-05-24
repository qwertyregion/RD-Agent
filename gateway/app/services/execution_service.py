"""Order routing: risk checks then paper or live multi-broker execution."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import HTTPException

from app.brokers.base import get_broker
from app.brokers.bybit import BybitAdapter
from app.brokers.tiger import TigerAdapter
from app.config import settings
from app.models.execution import OrderRequest, OrderResponse, PnLSnapshot, Position
from app.services.paper_adapter import PaperAdapter
from app.services.risk_manager import RiskManager


class ExecutionService:
    def __init__(self) -> None:
        self.risk = RiskManager()
        self.paper = PaperAdapter()
        self._pnl_queues: set[asyncio.Queue[PnLSnapshot]] = set()

    @property
    def mode(self) -> str:
        return settings.execution_mode

    async def _mark_prices(
        self,
        symbols: list[str],
        broker: str = "bybit",
        category: str = "linear",
    ) -> dict[str, float]:
        adapter = get_broker(broker)
        prices: dict[str, float] = {}
        for symbol in symbols:
            ticker = await adapter.get_ticker(symbol=symbol, category=category)
            prices[symbol] = ticker.lastPrice
        return prices

    async def _current_positions(self, broker: str = "bybit", category: str = "linear") -> list[Position]:
        if self.mode == "paper":
            symbols = list(self.paper._positions.keys())
            if not symbols:
                return []
            marks = await self._mark_prices(symbols, broker=broker, category=category)
            return await self.paper.get_positions(marks)

        adapter = get_broker(broker)
        if isinstance(adapter, BybitAdapter):
            return await adapter.get_positions(category=category)
        if isinstance(adapter, TigerAdapter):
            return await adapter.get_positions(category=category)
        return []

    async def submit_order(self, order: OrderRequest) -> OrderResponse:
        if (
            order.broker == "bybit"
            and settings.bybit_testnet is False
            and self.mode == "live"
        ):
            raise HTTPException(status_code=403, detail="Live Bybit mainnet orders are disabled")

        broker = get_broker(order.broker)
        ticker = await broker.get_ticker(symbol=order.symbol, category=order.category)
        mark_price = ticker.lastPrice
        positions = await self._current_positions(broker=order.broker, category=order.category)

        risk = self.risk.check_order(order, mark_price=mark_price, positions=positions)
        if not risk.allowed:
            raise HTTPException(status_code=422, detail={"reasons": risk.reasons})

        if self.mode == "paper":
            response = await self.paper.place_order(order, mark_price=mark_price)
        elif isinstance(broker, BybitAdapter):
            response = await broker.place_order(order)
        elif isinstance(broker, TigerAdapter):
            response = await broker.place_order(order)
        else:
            raise HTTPException(status_code=400, detail=f"Live execution not supported for broker: {order.broker}")

        await self._broadcast_pnl(broker=order.broker, category=order.category)
        return response

    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
        broker: str = "bybit",
        category: str = "linear",
    ) -> dict[str, str]:
        if self.mode == "paper":
            if order_id not in self.paper._orders:
                raise HTTPException(status_code=404, detail="Order not found")
            return {"status": "cancelled", "order_id": order_id}

        adapter = get_broker(broker)
        if isinstance(adapter, BybitAdapter):
            await adapter.cancel_order(symbol=symbol, order_id=order_id, category=category)
            return {"status": "cancelled", "order_id": order_id}
        raise HTTPException(status_code=400, detail=f"Cancel not supported for broker: {broker}")

    async def get_positions(self, broker: str = "bybit", category: str = "linear") -> list[Position]:
        return await self._current_positions(broker=broker, category=category)

    async def get_pnl_snapshot(self, broker: str = "bybit", category: str = "linear") -> PnLSnapshot:
        positions = await self._current_positions(broker=broker, category=category)
        unrealized = sum(p.unrealized_pnl for p in positions)
        realized = self.paper.total_realized_pnl() if self.mode == "paper" else 0.0

        return PnLSnapshot(
            mode=self.mode,
            total_unrealized_pnl=unrealized,
            total_realized_pnl=realized,
            daily_pnl=self.risk.daily_pnl,
            kill_switch_active=self.risk.is_kill_switch_active(),
            positions=positions,
        )

    def subscribe_pnl(self) -> asyncio.Queue[PnLSnapshot]:
        queue: asyncio.Queue[PnLSnapshot] = asyncio.Queue(maxsize=8)
        self._pnl_queues.add(queue)
        return queue

    def unsubscribe_pnl(self, queue: asyncio.Queue[PnLSnapshot]) -> None:
        self._pnl_queues.discard(queue)

    async def _broadcast_pnl(self, broker: str = "bybit", category: str = "linear") -> None:
        snapshot = await self.get_pnl_snapshot(broker=broker, category=category)
        dead: list[asyncio.Queue[PnLSnapshot]] = []
        for queue in self._pnl_queues:
            try:
                queue.put_nowait(snapshot)
            except asyncio.QueueFull:
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    queue.put_nowait(snapshot)
                except asyncio.QueueFull:
                    dead.append(queue)
        for queue in dead:
            self.unsubscribe_pnl(queue)

    async def get_status(self) -> dict[str, Any]:
        from app.brokers.base import BROKER_REGISTRY

        return {
            "mode": self.mode,
            "brokers": sorted(BROKER_REGISTRY.keys()),
            "kill_switch_active": self.risk.is_kill_switch_active(),
            "kill_switch_reason": self.risk.kill_switch_reason(),
            "daily_pnl": self.risk.daily_pnl,
            "limits": {
                "max_order_notional": self.risk.max_order_notional,
                "max_position_usd": self.risk.max_position_usd,
                "daily_loss_limit": self.risk.daily_loss_limit,
            },
        }


execution_service = ExecutionService()
