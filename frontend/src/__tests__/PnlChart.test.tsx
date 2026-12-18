import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => children,
  LineChart: ({ data, children }: { data: { value: number }[]; children: React.ReactNode }) => (
    <svg data-testid="line-chart" data-points={data.length}>{children}</svg>
  ),
  Line: () => null,
  XAxis: () => null,
  YAxis: () => null,
  Tooltip: () => null,
}));

vi.mock("@/lib/api", () => ({
  api: { getPortfolioHistory: vi.fn() },
  apiFetch: vi.fn(),
}));

import { api } from "@/lib/api";
import PnlChart from "@/components/PnlChart";

describe("PnlChart", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("fetches history from the portfolio history endpoint", async () => {
    vi.mocked(api.getPortfolioHistory).mockResolvedValue([]);
    render(<PnlChart />);
    await waitFor(() => expect(api.getPortfolioHistory).toHaveBeenCalledTimes(1));
  });

  it("shows placeholder with fewer than two snapshots", async () => {
    vi.mocked(api.getPortfolioHistory).mockResolvedValue([
      { total_value: 10000, recorded_at: "2026-01-01T10:00:00Z" },
    ]);
    render(<PnlChart />);
    await waitFor(() => expect(api.getPortfolioHistory).toHaveBeenCalled());
    expect(screen.getByText("Waiting for data...")).toBeInTheDocument();
  });

  it("renders a line chart with one point per snapshot", async () => {
    vi.mocked(api.getPortfolioHistory).mockResolvedValue([
      { total_value: 10000, recorded_at: "2026-01-01T10:00:00Z" },
      { total_value: 10100, recorded_at: "2026-01-01T10:01:00Z" },
      { total_value: 10050, recorded_at: "2026-01-01T10:02:00Z" },
    ]);
    render(<PnlChart />);
    const chart = await screen.findByTestId("line-chart");
    expect(chart.getAttribute("data-points")).toBe("3");
  });

  it("keeps placeholder when the API fails", async () => {
    vi.mocked(api.getPortfolioHistory).mockRejectedValue(new Error("down"));
    render(<PnlChart />);
    await waitFor(() => expect(api.getPortfolioHistory).toHaveBeenCalled());
    expect(screen.getByText("Waiting for data...")).toBeInTheDocument();
  });
});
