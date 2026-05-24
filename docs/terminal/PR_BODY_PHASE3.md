## Summary

This PR delivers **Phase 2 closure** and **Phase 3 Execution Desk** for the RD-Agent Terminal:

- **Gateway:** FastAPI execution router with `RiskManager`, `PaperAdapter`, Bybit order methods, WebSocket P&L stream
- **Terminal:** Execution Desk tab (order ticket, positions, kill switch), Research Lab equity curve markers, signal prefill to execution
- **Legacy UI:** Vue Playground deprecation banner pointing to React terminal (`localhost:5173`)
- **Docs:** E2E agent run checklist, Phase 2 closure plan, Phase 3 implementation plan

Additive only — no changes to `rdagent/` core or qlib execution paths.

## Architecture

```
terminal/ → gateway:6900 → PaperAdapter | BybitAdapter (testnet)
                        → /api/v1/execution/* + WS /ws/pnl
```

Default mode: `EXECUTION_MODE=paper` (no trade keys required).

## Test plan

- [ ] `cd gateway && python -m pytest tests -q` → 23+ passed
- [ ] `cd terminal && npm run build` → success
- [ ] Gateway health: `curl http://localhost:6900/api/v1/health`
- [ ] Market tab: BTCUSDT klines render on Lightweight Charts
- [ ] Execution Desk: paper Buy 0.001 BTCUSDT → filled, position visible
- [ ] Risk gate: qty=1 BTC → 422 rejection
- [ ] Research Lab: equity curve markers (amber dots) on trace with ret.pkl
- [ ] Research Lab → **Use as signal** → prefills Execution Desk (manual confirm)
- [ ] Vue Playground shows deprecation banner

## Breaking changes

None.

## Config (optional)

```env
EXECUTION_MODE=paper
MAX_ORDER_NOTIONAL=1000
MAX_POSITION_USD=5000
DAILY_LOSS_LIMIT=500
BYBIT_TESTNET=true
```
