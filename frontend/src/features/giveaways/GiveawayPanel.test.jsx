import { fireEvent, render, screen, waitFor } from "@testing-library/react";

jest.mock("../../ui/ui.css", () => ({}));
jest.mock("../../ui/tokens.css", () => ({}));
jest.mock("../../ui/Button/Button.css", () => ({}));
jest.mock("../../ui/Badge/Badge.css", () => ({}));
jest.mock("../../ui/Card/Card.css", () => ({}));
jest.mock("../../ui/FormField/FormField.css", () => ({}));
jest.mock("../../ui/EmptyState/EmptyState.css", () => ({}));
jest.mock("../../ui/Modal/Modal.css", () => ({}));
jest.mock("../../ui/Layout/Layout.css", () => ({}));
jest.mock("./GiveawayInterestList.css", () => ({}));
jest.mock("./GiveawayPanel.css", () => ({}));
jest.mock("./api", () => ({
  giveawayApi: {},
}));

import GiveawayPanel from "./GiveawayPanel";

describe("GiveawayPanel", () => {
  test("shows an empty owner interest state", async () => {
    const api = {
      listInterests: jest.fn().mockResolvedValue([]),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        isOwner
        api={api}
      />,
    );
    await waitFor(() =>
      expect(
        screen.getByRole("heading", { name: "No interested people" }),
      ).toBeVisible(),
    );
  });

  test("allows a registered visitor to express interest", async () => {
    const api = {
      expressInterest: jest.fn().mockResolvedValue({ id: 1 }),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        authenticated
        api={api}
      />,
    );

    fireEvent.change(screen.getByRole("textbox"), {
      target: { value: "I need this for university" },
    });
    fireEvent.click(screen.getByRole("button", { name: "I'm interested" }));

    await waitFor(() =>
      expect(api.expressInterest).toHaveBeenCalledWith(
        1,
        "I need this for university",
        undefined,
      ),
    );
    expect(await screen.findByText("Interest recorded")).toBeVisible();
  });

  test("shows owner interests and owner-only selection controls", async () => {
    const api = {
      listInterests: jest
        .fn()
        .mockResolvedValue([
          { id: 1, user_id: 20, note: "I study at 6 Kilo", selected: false },
        ]),
      selectRecipient: jest.fn().mockResolvedValue({ user_id: 20, selected: true }),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        isOwner
        api={api}
      />,
    );

    const choose = await screen.findByRole("button", { name: "Choose" });
    fireEvent.click(choose);
    await waitFor(() =>
      expect(api.selectRecipient).toHaveBeenCalledWith(1, 20, undefined),
    );
  });

  test("shows You were selected to the recipient", () => {
    render(
      <GiveawayPanel
        listing={{
          id: 1,
          owner_id: 10,
          type: "giveaway",
          status: "reserved",
          selected_recipient_id: 20,
        }}
        isSelectedRecipient
        api={{}}
        viewerActions={{ interest: false }}
      />,
    );
    expect(screen.getByText("You were selected")).toBeVisible();
  });

  test("shows loading state while owner interests are fetched", () => {
    const api = {
      listInterests: jest.fn(
        () =>
          new Promise(() => {
            // Intentionally unresolved for loading-state verification.
          }),
      ),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        isOwner
        api={api}
      />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Loading interested people");
  });

  test("shows owner API errors", async () => {
    const api = {
      listInterests: jest.fn().mockRejectedValue(new Error("Could not load interests")),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        isOwner
        api={api}
      />,
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Could not load interests",
    );
  });

  test("validates note length and prevents submission", () => {
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        authenticated
        api={{ expressInterest: jest.fn() }}
      />,
    );
    fireEvent.change(screen.getByRole("textbox"), {
      target: { value: "x".repeat(301) },
    });
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Note must be 300 characters or fewer",
    );
    expect(screen.getByRole("button", { name: "I'm interested" })).toBeDisabled();
  });

  test("allows withdrawing recorded interest", async () => {
    const api = {
      withdrawInterest: jest.fn().mockResolvedValue(null),
    };
    render(
      <GiveawayPanel
        listing={{ id: 1, owner_id: 10, type: "giveaway", status: "available" }}
        authenticated
        viewerActions={{ interest: true }}
        api={api}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Withdraw interest" }));
    await waitFor(() =>
      expect(api.withdrawInterest).toHaveBeenCalledWith(1, undefined),
    );
  });
});
