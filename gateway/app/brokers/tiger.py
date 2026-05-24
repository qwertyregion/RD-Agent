"""Tiger Trade broker adapter — mock mode + optional tigeropen live."""

from __future__ import annotations

import asyncio
import hashlib
import math
import time
from typing import Any

from app.brokers.base import register_broker
from app.brokers.errors import BrokerNotFoundError, BrokerUpstreamError
from app.config import settings
from app.models.execution import OrderRequest, OrderResponse, OrderSide, OrderType, Position
from app.models.market import OHLCVBar, Symbol, Ticker

try:
    from tigeropen.common.util.contract_utils import stock_contract
    from tigeropen.common.util.order_utils import limit_order, market_order
    from tigeropen.quote.quote_client import QuoteClient
    from tigeropen.tiger_open_config import TigerOpenClientConfig
    from tigeropen.trade.trade_client import TradeClient

    TIGEROPEN_AVAILABLE = True
except ImportError:
    TIGEROPEN_AVAILABLE = False

MOCK_SYMBOLS: dict[str, list[dict[str, str]]] = {
    "US": [
        {"symbol": "AAPL", "baseCoin": "AAPL", "quoteCoin": "USD"},
        {"symbol": "TSLA", "baseCoin": "TSLA", "quoteCoin": "USD"},
        {"symbol": "MSFT", "baseCoin": "MSFT", "quoteCoin": "USD"},
        {"symbol": "GOOGL", "baseCoin": "GOOGL", "quoteCoin": "USD"},
        {"symbol": "NVDA", "baseCoin": "NVDA", "quoteCoin": "USD"},
    ],
    "HK": [
        {"symbol": "00700", "baseCoin": "00700", "quoteCoin": "HKD"},
        {"symbol": "09988", "baseCoin": "09988", "quoteCoin": "HKD"},
    ],
    "CN": [
        {"symbol": "600519", "baseCoin": "600519", "quoteCoin": "CNY"},
        {"symbol": "000001", "baseCoin": "000001", "quoteCoin": "CNY"},
    ],
}

MOCK_PRICES: dict[str, float] = {
    "AAPL": 195.0,
    "TSLA": 245.0,
    "MSFT": 420.0,
    "GOOGL": 175.0,
    "NVDA": 880.0,
    "00700": 380.0,
    "09988": 85.0,
    "600519": 1680.0,
    "000001": 12.5,
}


def _interval_seconds(interval: str) -> int:
    mapping = {"1": 60, "5": 300, "15": 900, "60": 3600, "240": 14400, "D": 86400}
    return mapping.get(interval, 86400)


def _mock_base_price(symbol: str) -> float:
    if symbol in MOCK_PRICES:
        return MOCK_PRICES[symbol]
    digest = hashlib.sha256(symbol.encode()).hexdigest()
    return 50.0 + (int(digest[:4], 16) % 500)


def _mock_klines(symbol: str, interval: str, limit: int) -> list[OHLCVBar]:
    step = _interval_seconds(interval)
    base = _mock_base_price(symbol)
    now = int(time.time())
    bars: list[OHLCVBar] = []
    for i in range(limit, 0, -1):
        t = now - i * step
        wave = math.sin(i / 7) * 0.02
        open_p = base * (1 + wave)
        close_p = open_p * (1 + math.cos(i / 5) * 0.01)
        high_p = max(open_p, close_p) * 1.005
        low_p = min(open_p, close_p) * 0.995
        bars.append(
            OHLCVBar(
                time=t,
                open=round(open_p, 2),
                high=round(high_p, 2),
                low=round(low_p, 2),
                close=round(close_p, 2),
                volume=round(1_000_000 + i * 1000, 0),
            )
        )
    return bars


@register_broker("tiger")
class TigerAdapter:
    broker_id = "tiger"
    market_type = "equities"

    def __init__(self) -> None:
        self._market = settings.tiger_market
        self._mock = settings.tiger_mock_mode or not self._has_live_config()
        self._quote_client = None
        self._trade_client = None
        if not self._mock and TIGEROPEN_AVAILABLE:
            self._init_live_clients()

    def _has_live_config(self) -> bool:
        return bool(settings.tiger_id and settings.tiger_account and settings.tiger_private_key_path)

    def _init_live_clients(self) -> None:
        if not TIGEROPEN_AVAILABLE:
            raise BrokerUpstreamError("tigeropen SDK not installed; pip install tigeropen")
        config = TigerOpenClientConfig()
        config.tiger_id = settings.tiger_id
        config.account = settings.tiger_account
        config.private_key = settings.tiger_private_key_path
        self._quote_client = QuoteClient(config)
        self._trade_client = TradeClient(config)

    @property
    def is_mock(self) -> bool:
        return self._mock

    async def get_symbols(self, category: str = "linear") -> list[Symbol]:
        _ = category
        market = self._market if self._market in MOCK_SYMBOLS else "US"
        return [
            Symbol(symbol=row["symbol"], baseCoin=row["baseCoin"], quoteCoin=row["quoteCoin"], status="Trading")
            for row in MOCK_SYMBOLS[market]
        ]

    async def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = 500,
        category: str = "linear",
    ) -> list[OHLCVBar]:
        _ = category
        capped = max(1, min(limit, 1000))
        if self._mock:
            return _mock_klines(symbol, interval, capped)

        if not self._quote_client:
            raise BrokerUpstreamError("Tiger live client not initialized")

        period = "day" if interval in {"D", "1D"} else "60min"
        df = await asyncio.to_thread(
            self._quote_client.get_bars,
            [symbol],
            period=period,
            limit=capped,
        )
        if df is None or df.empty:
            raise BrokerNotFoundError(f"Symbol not found: {symbol}")
        bars: list[OHLCVBar] = []
        for _, row in df.iterrows():
            ts = row.get("time", row.name)
            if hasattr(ts, "timestamp"):
                t = int(ts.timestamp())
            else:
                t = int(ts) // 1000 if int(ts) > 1_000_000_000_000 else int(ts)
            bars.append(
                OHLCVBar(
                    time=t,
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume", 0)),
                )
            )
        bars.sort(key=lambda b: b.time)
        return bars

    async def get_ticker(self, symbol: str, category: str = "linear") -> Ticker:
        _ = category
        if self._mock:
            price = _mock_base_price(symbol)
            return Ticker(
                symbol=symbol,
                lastPrice=price,
                price24hPcnt=0.012,
                volume24h=5_000_000,
                highPrice24h=price * 1.02,
                lowPrice24h=price * 0.98,
            )

        if not self._quote_client:
            raise BrokerUpstreamError("Tiger live client not initialized")

        df = await asyncio.to_thread(self._quote_client.get_stock_briefs, [symbol])
        if df is None or df.empty:
            raise BrokerNotFoundError(f"Symbol not found: {symbol}")
        row = df.iloc[0]
        latest = float(row.get("latest_price", row.get("close", 0)))
        prev = float(row.get("pre_close", latest))
        pct = ((latest - prev) / prev) if prev else 0.0
        return Ticker(
            symbol=symbol,
            lastPrice=latest,
            price24hPcnt=pct,
            volume24h=float(row.get("volume", 0)),
            highPrice24h=float(row.get("high", latest)),
            lowPrice24h=float(row.get("low", latest)),
        )

    async def place_order(self, order: OrderRequest) -> OrderResponse:
        if self._mock:
            raise BrokerUpstreamError("Tiger live orders require TIGER_MOCK_MODE=false and credentials")

        if not self._trade_client:
            raise BrokerUpstreamError("Tiger trade client not initialized")

        currency = "USD" if self._market == "US" else "HKD" if self._market == "HK" else "CNY"
        contract = stock_contract(order.symbol, currency)
        action = order.side.value
        if order.order_type == OrderType.MARKET:
            tiger_order = market_order(
                account=settings.tiger_account,
                contract=contract,
                action=action,
                quantity=int(order.qty),
            )
        else:
            if order.price is None:
                raise BrokerUpstreamError("Limit orders require price")
            tiger_order = limit_order(
                account=settings.tiger_account,
                contract=contract,
                action=action,
                quantity=int(order.qty),
                limit_price=order.price,
            )

        order_id = await asyncio.to_thread(self._trade_client.place_order, tiger_order)
        return OrderResponse(
            order_id=str(order_id),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            qty=order.qty,
            price=order.price,
            fill_price=order.price,
            status="Submitted",
            mode="live",
        )

    async def get_positions(self, category: str = "linear") -> list[Position]:
        _ = category
        if self._mock or not self._trade_client:
            return []

        assets = await asyncio.to_thread(
            self._trade_client.get_assets,
            account=settings.tiger_account,
        )
        positions: list[Position] = []
        for row in getattr(assets, "positions", []) or []:
            size = float(getattr(row, "quantity", 0) or 0)
            if size <= 0:
                continue
            avg = float(getattr(row, "average_cost", 0) or 0)
            mark = float(getattr(row, "market_price", avg) or avg)
            symbol = getattr(row, "symbol", "")
            positions.append(
                Position(
                    symbol=symbol,
                    side="Buy",
                    size=size,
                    avg_price=avg,
                    mark_price=mark,
                    unrealized_pnl=size * (mark - avg),
                    notional_usd=size * mark,
                )
            )
        return positions
