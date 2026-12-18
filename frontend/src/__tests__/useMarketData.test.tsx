import { renderHook, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useMarketData, MAX_HISTORY } from "@/hooks/useMarketData";

type Listener = (e: MessageEvent) => void;

class FakeEventSource {
  static CLOSED = 2;
  static instances: FakeEventSource[] = [];
  url: string;
  readyState = 0;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  listeners: Record<string, Listener[]> = {};
  close = vi.fn(() => {
    this.readyState = 2;
  });
  constructor(url: string) {
    this.url = url;
    FakeEventSource.instances.push(this);
  }
  addEventListener(type: string, fn: Listener) {
    (this.listeners[type] ??= []).push(fn);
  }
  emit(type: string, data: unknown) {
    for (const fn of this.listeners[type] ?? [])
      fn({ data: typeof data === "string" ? data : JSON.stringify(data) } as MessageEvent);
  }
}

const upd = (ticker: string, price: number, prev = price) => ({
  ticker,
  price,
  previous_price: prev,
  timestamp: "2026-01-01T00:00:00Z",
  direction: price > prev ? "up" : price < prev ? "down" : "flat",
});

describe("useMarketData", () => {
  beforeEach(() => {
    FakeEventSource.instances = [];
    vi.stubGlobal("EventSource", FakeEventSource);
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("connects to /api/stream/prices and reports connection status", () => {
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    expect(es.url).toBe("/api/stream/prices");
    expect(result.current.connectionStatus).toBe("reconnecting");

    act(() => es.onopen?.());
    expect(result.current.connectionStatus).toBe("connected");
  });

  it("shows reconnecting while the browser retries, disconnected when closed", () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    act(() => es.onopen?.());

    es.readyState = 0; // CONNECTING: browser auto-retry
    act(() => es.onerror?.());
    expect(result.current.connectionStatus).toBe("reconnecting");

    es.readyState = 2; // CLOSED: browser gave up
    act(() => es.onerror?.());
    expect(result.current.connectionStatus).toBe("disconnected");

    // we retry with a fresh EventSource
    act(() => {
      vi.advanceTimersByTime(3500);
    });
    expect(FakeEventSource.instances).toHaveLength(2);
  });

  it("updates prices and accumulates history per ticker", () => {
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];

    act(() => es.emit("price", upd("AAPL", 100)));
    act(() => es.emit("price", upd("AAPL", 101, 100)));
    act(() => es.emit("price", upd("MSFT", 300)));

    expect(result.current.prices.AAPL.price).toBe(101);
    expect(result.current.prices.AAPL.direction).toBe("up");
    expect(result.current.prices.MSFT.price).toBe(300);
    expect(result.current.priceHistory.AAPL.map((p) => p.price)).toEqual([100, 101]);
    expect(result.current.priceHistory.MSFT).toHaveLength(1);
  });

  it("produces a new priceHistory reference on each update", () => {
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    act(() => es.emit("price", upd("AAPL", 100)));
    const first = result.current.priceHistory;
    act(() => es.emit("price", upd("AAPL", 101)));
    expect(result.current.priceHistory).not.toBe(first);
    expect(first.AAPL).toHaveLength(1);
  });

  it("caps history length", () => {
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    act(() => {
      for (let i = 0; i < MAX_HISTORY + 20; i++) es.emit("price", upd("AAPL", 100 + i));
    });
    const h = result.current.priceHistory.AAPL;
    expect(h).toHaveLength(MAX_HISTORY);
    expect(h[h.length - 1].price).toBe(100 + MAX_HISTORY + 19);
  });

  it("accepts array payloads and ignores malformed events", () => {
    const { result } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    act(() => es.emit("price", [upd("AAPL", 1), upd("MSFT", 2)]));
    act(() => es.emit("price", "not json{"));
    expect(Object.keys(result.current.prices).sort()).toEqual(["AAPL", "MSFT"]);
  });

  it("closes the EventSource on unmount", () => {
    const { unmount } = renderHook(() => useMarketData());
    const es = FakeEventSource.instances[0];
    unmount();
    expect(es.close).toHaveBeenCalled();
  });
});
