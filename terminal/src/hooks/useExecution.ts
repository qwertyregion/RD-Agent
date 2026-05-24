import {
  activateKillSwitch,
  deactivateKillSwitch,
  fetchExecutionStatus,
  fetchPnL,
  fetchPositions,
  pnlWebSocketUrl,
  submitOrder,
} from "@/lib/executionApi";
import type { OrderRequest, PnLSnapshot } from "@/lib/executionTypes";
import type { ActiveBroker } from "@/stores/workspaceStore";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

export function useExecutionStatus() {
  return useQuery({
    queryKey: ["execution", "status"],
    queryFn: fetchExecutionStatus,
    refetchInterval: 10_000,
  });
}

export function usePositions(broker: ActiveBroker = "bybit") {
  return useQuery({
    queryKey: ["execution", "positions", broker],
    queryFn: () => fetchPositions(broker),
    refetchInterval: 5_000,
  });
}

export function usePnL(broker: ActiveBroker = "bybit") {
  return useQuery({
    queryKey: ["execution", "pnl", broker],
    queryFn: () => fetchPnL(broker),
    refetchInterval: 5_000,
  });
}

export function useSubmitOrder() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: OrderRequest) => submitOrder(body),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["execution"] });
    },
  });
}

export function useKillSwitch() {
  const queryClient = useQueryClient();
  const activate = useMutation({
    mutationFn: (reason?: string) => activateKillSwitch(reason),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["execution"] }),
  });
  const deactivate = useMutation({
    mutationFn: () => deactivateKillSwitch(),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["execution"] }),
  });
  return { activate, deactivate };
}

export function usePnLWebSocket(broker: ActiveBroker = "bybit", enabled = true) {
  const [snapshot, setSnapshot] = useState<PnLSnapshot | null>(null);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!enabled) return;
    const ws = new WebSocket(pnlWebSocketUrl(broker));
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (event) => {
      try {
        setSnapshot(JSON.parse(event.data as string) as PnLSnapshot);
      } catch {
        // ignore malformed payloads
      }
    };
    return () => ws.close();
  }, [broker, enabled]);

  return { snapshot, connected };
}
