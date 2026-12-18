import { render } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";

const lineProps: Record<string, unknown>[] = [];
vi.mock("recharts", () => ({
  LineChart: ({ children }: { children: React.ReactNode }) => (
    <svg data-testid="spark">{children}</svg>
  ),
  Line: (p: Record<string, unknown>) => {
    lineProps.push(p);
    return null;
  },
  YAxis: () => null,
}));

import Sparkline from "@/components/Sparkline";

describe("Sparkline", () => {
  it("renders nothing with fewer than 2 points", () => {
    const { container } = render(<Sparkline data={[{ price: 1 }]} />);
    expect(container.firstChild).toBeNull();
  });

  it("is green when price is up since first point, red when down", () => {
    lineProps.length = 0;
    const { getAllByTestId, rerender } = render(
      <Sparkline data={[{ price: 1 }, { price: 2 }]} />,
    );
    expect(getAllByTestId("spark")).toHaveLength(1);
    expect(lineProps.at(-1)?.stroke).toBe("#3fb950");
    rerender(<Sparkline data={[{ price: 2 }, { price: 1 }]} />);
    expect(lineProps.at(-1)?.stroke).toBe("#f85149");
  });
});
