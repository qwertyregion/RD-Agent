## Summary

This PR adds **Phase 4 multi-market expansion** — Tiger Trade equities adapter and broker switching in the terminal:

- **TigerAdapter** (`gateway/app/brokers/tiger.py`): US/HK/CN equities in **mock mode** by default (no SDK/credentials); optional live mode via `tigeropen` when configured
- **Multi-broker execution:** orders/PnL/WS accept `broker=bybit|tiger`
- **Terminal:** broker selector (Bybit crypto | Tiger equities), default symbols per broker (BTCUSDT / AAPL)
- **OpenBB stub:** `GET /api/v1/openbb/status` for future widget integration
- **Docs:** Phase 4 implementation plan, DEVELOPMENT.md Tiger setup

Depends on Phase 3 execution infrastructure. Additive only — no `rdagent/` changes.

## Architecture

```
Terminal broker selector
  → GET /api/v1/market/*?broker=tiger
  → TigerAdapter (mock | tigeropen live)
  → POST /api/v1/execution/orders { broker: "tiger" }
  → RiskManager → PaperAdapter
```

## Test plan

- [ ] `cd gateway && python -m pytest tests -q` → 29 passed
- [ ] `cd terminal && npm run build` → success
- [ ] Switch broker to **Tiger** → AAPL chart + ticker (mock data)
- [ ] Execution Desk: paper Buy 1 AAPL via `broker=tiger` → filled
- [ ] Switch back to **Bybit** → BTCUSDT market data unchanged
- [ ] `curl http://localhost:6900/api/v1/openbb/status` → `configured: false`
- [ ] `curl http://localhost:6900/api/v1/health` → brokers include `bybit`, `tiger`

## Breaking changes

None. Existing Bybit flows unchanged; `activeBroker` persisted in terminal workspace store.

## Config (optional)

```env
TIGER_MOCK_MODE=true
TIGER_MARKET=US
# Live Tiger (optional):
# pip install tigeropen
# TIGER_MOCK_MODE=false
# TIGER_ID=...
# TIGER_ACCOUNT=...
# TIGER_PRIVATE_KEY_PATH=...
```

## Stacked on Phase 3

If Phase 3 PR is not merged yet, this branch includes all Phase 3 commits. Merge Phase 3 first, then rebase this branch onto `main` before final merge.
