import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import Panel from "@/components/Panel";

describe("Panel", () => {
  it("renders title and children", () => {
    render(<Panel title="Watchlist"><span>content</span></Panel>);
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Watchlist");
    expect(screen.getByText("content")).toBeInTheDocument();
  });

  it("shows placeholder without children and applies className", () => {
    const { container } = render(<Panel title="Empty" className="custom-x" />);
    expect(screen.getByText("--")).toBeInTheDocument();
    expect(container.firstChild).toHaveClass("custom-x");
  });
});
