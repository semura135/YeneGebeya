import { fireEvent, render, screen } from "@testing-library/react";
jest.mock("./Button.css", () => ({}));
import Button from "./Button.jsx";

describe("Button", () => {
  test("renders a native button with the default button type", () => {
    render(<Button>Continue</Button>);
    expect(screen.getByRole("button", { name: "Continue" })).toHaveAttribute("type", "button");
  });

  test.each(["primary", "secondary", "outline", "ghost", "destructive"])(
    "supports the %s variant",
    (variant) => {
      render(<Button variant={variant}>{variant}</Button>);
      expect(screen.getByRole("button", { name: variant })).toBeEnabled();
    },
  );

  test("calls the click handler and passes native props", () => {
    const handleClick = jest.fn();
    render(<Button aria-label="Save item" onClick={handleClick}>Save</Button>);
    fireEvent.click(screen.getByRole("button", { name: "Save item" }));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  test("disables a button and an accessible loading button", () => {
    const { rerender } = render(<Button disabled>Disabled</Button>);
    expect(screen.getByRole("button", { name: "Disabled" })).toBeDisabled();

    rerender(<Button loading>Submit</Button>);
    expect(screen.getByRole("button", { name: "Loading..." })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Loading..." })).toHaveAttribute("aria-busy", "true");
  });
});
