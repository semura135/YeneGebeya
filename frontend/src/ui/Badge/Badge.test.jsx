import { render, screen } from "@testing-library/react";
jest.mock("./Badge.css", () => ({}));
import Badge from "./Badge.jsx";

describe("Badge", () => {
  test.each([
    ["Sale", "sale"],
    ["Give away", "giveaway"],
    ["Exchange", "exchange"],
    ["Pending", "pending"],
    ["Accepted", "accepted"],
    ["Reserved", "reserved"],
    ["Completed", "completed"],
    ["Rejected", "rejected"],
    ["Closed", "closed"],
    ["Neutral", "neutral"],
    ["Danger", "danger"],
  ])("renders readable %s text", (text, variant) => {
    render(<Badge variant={variant}>{text}</Badge>);
    expect(screen.getByText(text)).toBeVisible();
  });
});
