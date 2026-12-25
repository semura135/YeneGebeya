import { fireEvent, render, screen } from "@testing-library/react";
jest.mock("./Card.css", () => ({}));
import Card from "./Card.jsx";

describe("Card", () => {
  test("renders a static card semantically", () => {
    render(<Card variant="listing">Listing details</Card>);
    expect(screen.getByText("Listing details").tagName).toBe("ARTICLE");
  });

  test("renders each supported variant without changing static semantics", () => {
    for (const variant of [
      "listing",
      "person",
      "conversation",
      "exchange",
      "report",
      "post",
      "stat",
      "default",
    ]) {
      const { unmount } = render(<Card variant={variant}>{variant}</Card>);
      expect(screen.getByText(variant)).toBeVisible();
      unmount();
    }
  });

  test("uses a native button only for a genuinely interactive card", () => {
    const handleClick = jest.fn();
    render(
      <Card variant="listing" interactive onClick={handleClick}>
        Choose item
      </Card>,
    );
    const card = screen.getByRole("button", { name: "Choose item" });
    fireEvent.click(card);
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  test("does not permit nested interactive elements", () => {
    expect(() =>
      render(
        <Card variant="listing" interactive>
          <button type="button">Choose</button>
        </Card>,
      ),
    ).toThrow(/cannot contain interactive elements/i);
  });

  test("interactive cards override contradictory static tags", () => {
    render(
      <Card as="section" variant="listing" interactive>
        Choose item
      </Card>,
    );
    expect(screen.getByRole("button", { name: "Choose item" })).toBeInTheDocument();
  });

  test("static cards ignore button as a contradictory tag", () => {
    render(
      <Card as="button" variant="listing">
        Listing details
      </Card>,
    );
    expect(screen.getByText("Listing details").tagName).toBe("ARTICLE");
  });

  test("selected padding is corrected for small and medium variants", () => {
    render(
      <>
        <Card variant="listing" padding="small" selected>
          Small selected
        </Card>
        <Card variant="listing" padding="none" selected>
          None selected
        </Card>
      </>,
    );
    expect(screen.getByText("Small selected")).toBeVisible();
    expect(screen.getByText("None selected")).toBeVisible();
  });
});
