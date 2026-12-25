import { render, screen } from "@testing-library/react";
jest.mock("./EmptyState.css", () => ({}));
jest.mock("../Button/Button.css", () => ({}));
import EmptyState from "./EmptyState.jsx";
import Button from "../Button/Button.jsx";

describe("EmptyState", () => {
  test("shows a title and a clear next step", () => {
    render(
      <EmptyState
        title="No listings yet"
        description="Post your first item."
        action={<Button>Post item</Button>}
      />,
    );
    expect(screen.getByRole("heading", { name: "No listings yet" })).toBeVisible();
    expect(screen.getByText("Post your first item.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Post item" })).toBeVisible();
  });

  test("renders primary and secondary actions", () => {
    render(
      <EmptyState
        title="No results"
        description="Try resetting the filters."
        action={<Button>Reset</Button>}
        secondaryAction={<Button variant="ghost">Browse all</Button>}
      />,
    );
    expect(screen.getByRole("button", { name: "Reset" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Browse all" })).toBeVisible();
  });
});
