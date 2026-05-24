# Phase 4 — Multi-market: Tiger + OpenBB

> **Branch:** `feat/terminal-phase4-tiger`  
> **Prerequisite:** Phase 3 merged (Execution Desk + RiskManager)  
> **Scope:** Tiger Trade equities (US/HK/CN), multi-broker terminal, OpenBB stub

---

## 1. Goals

| Goal | Description |
|------|-------------|
| TigerAdapter | US/HK/CN equities market data + execution |
| Multi-broker UI | Broker selector: Bybit (crypto) \| Tiger (equities) |
| Mock mode | Dev without Tiger credentials or `tigeropen` SDK |
| Live Tiger | Optional when `TIGER_ID` + private key configured |
| OpenBB stub | Status endpoint + docs for future widgets |

---

## 2. Architecture

```
Terminal broker selector (bybit | tiger)
    ↓
GET /api/v1/market/*?broker=tiger
    ↓
TigerAdapter (mock | live tigeropen)
    ↓
POST /api/v1/execution/orders { broker: "tiger" }
    ↓
RiskManager → PaperAdapter | TigerAdapter.place_order()
```

---

## 3. Prompt Sequence Phase 4

### P4-1 — Plan + config

```
Add PHASE4 docs, tiger config in gateway/app/config.py:
TIGER_MOCK_MODE, TIGER_ID, TIGER_ACCOUNT, TIGER_PRIVATE_KEY_PATH, TIGER_MARKET
```

### P4-2 — TigerAdapter

```
gateway/app/brokers/tiger.py:
- register_broker("tiger")
- mock: static US/HK/CN symbols, synthetic klines, static tickers
- live: tigeropen QuoteClient/TradeClient when installed + creds
- place_order, get_positions for live mode
Tests: gateway/tests/test_tiger.py
```

### P4-3 — Multi-broker execution

```
execution_service.py:
- mark prices via order.broker (not hardcoded bybit)
- live Tiger orders when EXECUTION_MODE=live and broker=tiger
```

### P4-4 — OpenBB stub

```
GET /api/v1/openbb/status — configured: false, docs link
Optional future: widgets.json proxy
```

### P4-5 — Terminal broker selector

```
workspaceStore.activeBroker
CommandCenter broker dropdown
Default symbols: BTCUSDT (bybit) | AAPL (tiger)
ExecutionDesk passes broker to orders
```

### P4-6 — Docs + Docker

```
DEVELOPMENT.md Tiger setup
docker-compose TIGER_* env vars
requirements.txt optional tigeropen comment
```

### P4-7 — QA

```
pytest gateway/tests (tiger + existing)
npm run build
Manual: switch broker → AAPL chart → paper order
```

---

## 4. Phase 4 DoD

- [x] TigerAdapter registered; mock mode works without SDK
- [x] Terminal switches Bybit ↔ Tiger
- [x] Paper order on AAPL via tiger broker
- [x] OpenBB status endpoint
- [x] Tests green; terminal build OK
- [x] No changes to `rdagent/` core

---

## 5. Out of scope

- IB / Alpaca adapters
- OpenBB full widget integration
- Crypto quant R&D scenario
- Production Tiger live trading without paper gate
