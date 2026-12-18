import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";

const setData = vi.fn();
const fitContent = vi.fn();
const remove = vi.fn();
vi.mock("lightweight-charts", () => ({
  createChart: () => ({
    addSeries: () => ({ setData }),
    timeScale: () => ({ fitContent }),
    applyOptions: vi.fn(),
    remove,
  }),
  LineSeries: "LineSeries",
  ColorType: { Solid: "solid" },
}));

class MockResizeObserver {
  observe = vi.fn();
  disconnect = vi.fn();
}
vi.stubGlobal("ResizeObserver", MockResizeObserver);

import MainChart from "@/components/MainChart";

const hist = {
  AAPL: [
    { price: 100, time: "2026-01-01T00:00:00Z" },
    { price: 101, time: "2026-01-01T00:00:01Z" },
  ],
};

describe("MainChart", () => {
  beforeEach(() => vi.clearAllMocks());

  it("prompts to select a ticker when none selected", () => {
    render(<MainChart ticker={null} priceHistory={hist} />);
    expect(screen.getByText(/select a ticker/i)).toBeInTheDocument();
    expect(setData).not.toHaveBeenCalled();
  });

  it("plots the selected ticker's history", () => {
    render(<MainChart ticker="AAPL" priceHistory={hist} />);
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(setData).toHaveBeenCalledTimes(1);
    const data = setData.mock.calls[0][0];
    expect(data.map((d: { value: number }) => d.value)).toEqual([100, 101]);
    expect(fitContent).toHaveBeenCalled();
  });

  it("de-duplicates points with identical second timestamps", () => {
    const dup = {
      AAPL: [
        { price: 100, time: "2026-01-01T00:00:00.100Z" },
        { price: 101, time: "2026-01-01T00:00:00.600Z" },
        { price: 102, time: "2026-01-01T00:00:01.000Z" },
      ],
    };
    render(<MainChart ticker="AAPL" priceHistory={dup} />);
    const data = setData.mock.calls[0][0];
    expect(data.map((d: { value: number }) => d.value)).toEqual([101, 102]);
  });

  it("removes the chart on unmount", () => {
    const { unmount } = render(<MainChart ticker="AAPL" priceHistory={hist} />);
    unmount();
    expect(remove).toHaveBeenCalled();
  });
});
