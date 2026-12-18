import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import PortfolioHeatmap from "@/components/PortfolioHeatmap";
import type { Position } from "@/lib/api";
import type { PriceMap } from "@/hooks/useMarketData";

function pos(ticker: string, quantity: number, avg_cost: number, current_price: number): Position {
  return { ticker, quantity, avg_cost, current_price, unrealized_pnl: 0, pnl_percent: 0 };
}

function tile(ticker: string): HTMLElement {
  return screen.getByText(ticker).parentElement as HTMLElement;
}

describe("PortfolioHeatmap", () => {
  it("shows empty state with no positions", () => {
    render(<PortfolioHeatmap positions={[]} prices={{}} />);
    expect(screen.getByText("No positions")).toBeInTheDocument();
  });

  it("renders a tile per position with P&L percent", () => {
    render(
      <PortfolioHeatmap
        positions={[pos("AAPL", 10, 100, 110), pos("TSLA", 5, 200, 190)]}
        prices={{}}
      />
    );
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("TSLA")).toBeInTheDocument();
    expect(screen.getByText("+10.0%")).toBeInTheDocument();
    expect(screen.getByText("-5.0%")).toBeInTheDocument();
  });

  it("sizes tiles by portfolio weight", () => {
    // AAPL value 3000, MSFT value 1000 -> 75% / 25%
    render(
      <PortfolioHeatmap
        positions={[pos("MSFT", 10, 100, 100), pos("AAPL", 30, 100, 100)]}
        prices={{}}
      />
    );
    expect(tile("AAPL").style.flexBasis).toBe("75%");
    expect(tile("MSFT").style.flexBasis).toBe("25%");
    expect(parseFloat(tile("AAPL").style.flexGrow)).toBeCloseTo(0.75);
  });

  it("colors profit green and loss red", () => {
    render(
      <PortfolioHeatmap
        positions={[pos("WIN", 10, 100, 120), pos("LOSE", 10, 100, 80)]}
        prices={{}}
      />
    );
    expect(tile("WIN").style.backgroundColor).toContain("63, 185, 80");
    expect(tile("LOSE").style.backgroundColor).toContain("248, 81, 73");
  });

  it("uses live prices over position snapshot price", () => {
    const prices: PriceMap = {
      AAPL: { ticker: "AAPL", price: 150, previous_price: 100, timestamp: "", direction: "up" },
    };
    render(<PortfolioHeatmap positions={[pos("AAPL", 10, 100, 100)]} prices={prices} />);
    expect(screen.getByText("+50.0%")).toBeInTheDocument();
  });
});
