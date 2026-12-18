import { render, screen, fireEvent, within, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import Watchlist from "@/components/Watchlist";

// Mock recharts to avoid canvas rendering issues
vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => children,
  LineChart: ({ children }: { children: React.ReactNode }) => <svg>{children}</svg>,
  Line: () => null,
}));

// Mock api
vi.mock("@/lib/api", () => ({
  api: {
    getWatchlist: vi.fn().mockResolvedValue([]),
    addTicker: vi.fn().mockResolvedValue({ ticker: "TEST" }),
    removeTicker: vi.fn().mockResolvedValue(undefined),
  },
  apiFetch: vi.fn(),
}));

import { api } from "@/lib/api";

const basePrices = {
  AAPL: {
    ticker: "AAPL",
    price: 150.25,
    previous_price: 149.0,
    timestamp: "2026-01-01T00:00:00Z",
    direction: "up" as const,
  },
};

describe("Watchlist", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getWatchlist).mockResolvedValue([]);
  });

  it("renders add ticker input", () => {
    render(
      <Watchlist
        prices={{}}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={vi.fn()}
      />
    );
    expect(screen.getByPlaceholderText("Add ticker")).toBeInTheDocument();
  });

  it("renders the add button", () => {
    const { container } = render(
      <Watchlist
        prices={{}}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={vi.fn()}
      />
    );
    const btn = within(container).getByRole("button", { name: "+" });
    expect(btn).toBeInTheDocument();
  });

  it("renders price data when available", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }]);

    render(
      <Watchlist
        prices={basePrices}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={vi.fn()}
      />
    );

    expect(await screen.findByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("150.25")).toBeInTheDocument();
  });

  it("adds a ticker via input", async () => {
    const { container } = render(
      <Watchlist
        prices={{}}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={vi.fn()}
      />
    );

    const input = screen.getByPlaceholderText("Add ticker");
    fireEvent.change(input, { target: { value: "tsla" } });
    // Wait for React to re-render with updated state before clicking
    await waitFor(() => expect(input).toHaveValue("tsla"));
    const addBtn = within(container).getByRole("button", { name: "+" });
    fireEvent.click(addBtn);

    expect(await screen.findByText("TSLA")).toBeInTheDocument();
    expect(api.addTicker).toHaveBeenCalledWith("TSLA");
  });

  it("calls onSelectTicker when clicking a row", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }]);
    const onSelect = vi.fn();

    render(
      <Watchlist
        prices={basePrices}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={onSelect}
      />
    );

    const row = await screen.findByText("AAPL");
    fireEvent.click(row);
    expect(onSelect).toHaveBeenCalledWith("AAPL");
  });

  it("renders table column headers", () => {
    const { container } = render(
      <Watchlist
        prices={{}}
        priceHistory={{}}
        selectedTicker={null}
        onSelectTicker={vi.fn()}
      />
    );
    const thead = container.querySelector("thead")!;
    expect(within(thead).getByText("Ticker")).toBeInTheDocument();
    expect(within(thead).getByText("Price")).toBeInTheDocument();
    expect(within(thead).getByText("Chg%")).toBeInTheDocument();
  });

  it("removes a ticker via the x button without selecting it", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }]);
    const onSelect = vi.fn();
    render(
      <Watchlist prices={basePrices} priceHistory={{}} selectedTicker="AAPL" onSelectTicker={onSelect} />
    );
    await screen.findByText("AAPL");
    fireEvent.click(screen.getByTitle("Remove"));
    expect(api.removeTicker).toHaveBeenCalledWith("AAPL");
    await waitFor(() => expect(screen.queryByText("AAPL")).not.toBeInTheDocument());
    expect(onSelect).not.toHaveBeenCalled();
  });

  it("rolls back an optimistic add when the API fails", async () => {
    vi.mocked(api.addTicker).mockRejectedValueOnce(new Error("409"));
    render(
      <Watchlist prices={{}} priceHistory={{}} selectedTicker="X" onSelectTicker={vi.fn()} />
    );
    const input = screen.getByPlaceholderText("Add ticker");
    fireEvent.change(input, { target: { value: "dup" } });
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(api.addTicker).toHaveBeenCalledWith("DUP"));
    await waitFor(() => expect(screen.queryByText("DUP")).not.toBeInTheDocument());
  });

  it("selects the first ticker by default when nothing is selected", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }, { ticker: "MSFT" }]);
    const onSelect = vi.fn();
    render(
      <Watchlist prices={{}} priceHistory={{}} selectedTicker={null} onSelectTicker={onSelect} />
    );
    await waitFor(() => expect(onSelect).toHaveBeenCalledWith("AAPL"));
  });

  it("re-fetches the watchlist when refreshToken changes", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }]);
    const { rerender } = render(
      <Watchlist prices={{}} priceHistory={{}} selectedTicker="AAPL" onSelectTicker={vi.fn()} refreshToken={0} />
    );
    await screen.findByText("AAPL");
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }, { ticker: "NVDA" }]);
    rerender(
      <Watchlist prices={{}} priceHistory={{}} selectedTicker="AAPL" onSelectTicker={vi.fn()} refreshToken={1} />
    );
    expect(await screen.findByText("NVDA")).toBeInTheDocument();
  });

  it("flashes the row only when the price changes, and fades", async () => {
    vi.mocked(api.getWatchlist).mockResolvedValue([{ ticker: "AAPL" }]);
    const mk = (price: number, prev: number) => ({
      AAPL: { ...basePrices.AAPL, price, previous_price: prev, direction: (price > prev ? "up" : price < prev ? "down" : "flat") as "up" | "down" | "flat" },
    });
    const props = { priceHistory: {}, selectedTicker: "AAPL", onSelectTicker: vi.fn() };
    const { rerender } = render(<Watchlist prices={mk(100, 100)} {...props} />);
    const cell = await screen.findByText("AAPL");
    const row = cell.closest("tr")!;
    expect(row.className).not.toMatch(/flash-/);

    rerender(<Watchlist prices={mk(101, 100)} {...props} />);
    expect(row).toHaveClass("flash-up");
    await waitFor(() => expect(row).toHaveClass("flash-fade"));
    expect(row).not.toHaveClass("flash-up");

    // identical re-send: no new flash
    rerender(<Watchlist prices={mk(101, 100)} {...props} />);
    expect(row).not.toHaveClass("flash-up");

    // second consecutive uptick flashes again; then a downtick flashes red
    rerender(<Watchlist prices={mk(102, 101)} {...props} />);
    expect(row).toHaveClass("flash-up");
    rerender(<Watchlist prices={mk(99, 102)} {...props} />);
    expect(row).toHaveClass("flash-down");
    expect(row).not.toHaveClass("flash-up");
  });
});
