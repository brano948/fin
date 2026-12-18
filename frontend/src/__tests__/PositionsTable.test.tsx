import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import PositionsTable from "@/components/PositionsTable";
import type { Position } from "@/lib/api";
import type { PriceMap } from "@/hooks/useMarketData";

const aapl: Position = {
  ticker: "AAPL",
  quantity: 10,
  avg_cost: 100,
  current_price: 110,
  unrealized_pnl: 100,
  pnl_percent: 10,
};

describe("PositionsTable", () => {
  it("shows empty state with no positions", () => {
    render(<PositionsTable positions={[]} prices={{}} />);
    expect(screen.getByText("No positions")).toBeInTheDocument();
  });

  it("renders all spec columns", () => {
    render(<PositionsTable positions={[aapl]} prices={{}} />);
    for (const h of ["Ticker", "Qty", "Avg", "Price", "P&L", "%"]) {
      expect(screen.getByText(h)).toBeInTheDocument();
    }
  });

  it("renders position values with profit styling", () => {
    render(<PositionsTable positions={[aapl]} prices={{}} />);
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("10")).toBeInTheDocument();
    expect(screen.getByText("$100.00")).toBeInTheDocument();
    expect(screen.getByText("$110.00")).toBeInTheDocument();
    const pnl = screen.getByText("+$100.00");
    expect(pnl).toHaveClass("text-green");
    expect(screen.getByText("+10.0%")).toHaveClass("text-green");
  });

  it("renders losses in red", () => {
    render(<PositionsTable positions={[{ ...aapl, current_price: 90 }]} prices={{}} />);
    expect(screen.getByText("$-100.00")).toHaveClass("text-red");
    expect(screen.getByText("-10.0%")).toHaveClass("text-red");
  });

  it("prefers live SSE price for current price and P&L", () => {
    const prices: PriceMap = {
      AAPL: { ticker: "AAPL", price: 120, previous_price: 110, timestamp: "", direction: "up" },
    };
    render(<PositionsTable positions={[aapl]} prices={prices} />);
    expect(screen.getByText("$120.00")).toBeInTheDocument();
    expect(screen.getByText("+$200.00")).toBeInTheDocument();
    expect(screen.getByText("+20.0%")).toBeInTheDocument();
  });
});
