import pytest

from app.brokers.tiger import TigerAdapter


@pytest.fixture
def adapter() -> TigerAdapter:
    return TigerAdapter()


@pytest.mark.asyncio
async def test_get_symbols_us(adapter: TigerAdapter) -> None:
    symbols = await adapter.get_symbols()
    assert len(symbols) >= 5
    assert symbols[0].symbol == "AAPL"


@pytest.mark.asyncio
async def test_get_klines_mock(adapter: TigerAdapter) -> None:
    bars = await adapter.get_klines("AAPL", "D", 10)
    assert len(bars) == 10
    assert bars[0].time < bars[-1].time


@pytest.mark.asyncio
async def test_get_ticker_mock(adapter: TigerAdapter) -> None:
    ticker = await adapter.get_ticker("AAPL")
    assert ticker.symbol == "AAPL"
    assert ticker.lastPrice > 0


@pytest.mark.asyncio
async def test_is_mock_by_default(adapter: TigerAdapter) -> None:
    assert adapter.is_mock is True
