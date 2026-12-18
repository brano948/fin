"use client";

import { useEffect, useState } from "react";
import type { ConnectionStatus } from "@/components/Header";

export interface PriceUpdate {
  ticker: string;
  price: number;
  previous_price: number;
  timestamp: string;
  direction: "up" | "down" | "flat";
}

export type PriceMap = Record<string, PriceUpdate>;
export type PriceHistory = Record<string, { price: number; time: string }[]>;

export const MAX_HISTORY = 500;
const RECONNECT_DELAY_MS = 3000;

export function useMarketData() {
  const [prices, setPrices] = useState<PriceMap>({});
  const [connectionStatus, setStatus] = useState<ConnectionStatus>("disconnected");
  const [priceHistory, setPriceHistory] = useState<PriceHistory>({});

  useEffect(() => {
    let es: EventSource | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let disposed = false;

    const onPrice = (event: MessageEvent) => {
      let data: PriceUpdate | PriceUpdate[];
      try {
        data = JSON.parse(event.data) as PriceUpdate | PriceUpdate[];
      } catch {
        return; // ignore malformed event
      }
      const updates = Array.isArray(data) ? data : [data];
      if (updates.length === 0) return;

      setPrices((prev) => {
        const next = { ...prev };
        for (const u of updates) next[u.ticker] = u;
        return next;
      });

      // Sparkline / chart history, accumulated since page load. Immutable
      // updates so consumers (effects, recharts) see new references.
      setPriceHistory((prev) => {
        const next = { ...prev };
        for (const u of updates) {
          const series = [
            ...(next[u.ticker] ?? []),
            { price: u.price, time: u.timestamp },
          ];
          next[u.ticker] =
            series.length > MAX_HISTORY ? series.slice(-MAX_HISTORY) : series;
        }
        return next;
      });
    };

    const connect = () => {
      if (disposed) return;
      setStatus("reconnecting");
      const source = new EventSource("/api/stream/prices");
      es = source;

      source.onopen = () => setStatus("connected");
      source.addEventListener("price", onPrice as EventListener);
      source.onerror = () => {
        if (source.readyState === EventSource.CLOSED) {
          // Browser gave up (e.g. non-200 response): show red and retry ourselves.
          setStatus("disconnected");
          source.close();
          if (!disposed) retryTimer = setTimeout(connect, RECONNECT_DELAY_MS);
        } else {
          // Browser is auto-retrying.
          setStatus("reconnecting");
        }
      };
    };

    connect();

    return () => {
      disposed = true;
      if (retryTimer) clearTimeout(retryTimer);
      es?.close();
    };
  }, []);

  return { prices, connectionStatus, priceHistory };
}
