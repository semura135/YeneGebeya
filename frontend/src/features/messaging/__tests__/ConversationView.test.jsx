import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";

import * as api from "../api";
import { ConversationView } from "../ConversationView";
import { MESSAGE_POLL_MS } from "../constants";
import { ME, conversation, message } from "../__fixtures__/data";

jest.mock("../api", () => {
  const actual = jest.requireActual("../api");
  return {
    ...actual,
    pollMessages: jest.fn(),
    sendMessage: jest.fn(),
    markConversationRead: jest.fn(),
    listConversations: jest.fn(),
  };
});

async function tick(ms) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
}

function renderView(props = {}) {
  return render(
    <ConversationView
      conversationId={10}
      conversation={conversation()}
      currentUserId={ME}
      onBack={() => {}}
      {...props}
    />,
  );
}

function messageList() {
  return within(screen.getByRole("list", { name: "Messages" }));
}

describe("ConversationView", () => {
  beforeEach(() => {
    jest.useFakeTimers();
    jest.resetAllMocks();
    api.markConversationRead.mockResolvedValue(null);
    api.pollMessages.mockResolvedValue({ items: [] });
  });
  afterEach(() => jest.useRealTimers());

  it("shows the listing, the other user and the messages", async () => {
    api.pollMessages.mockResolvedValueOnce({
      items: [
        message(1, { sender_id: ME, body: "Hi, I would love the jacket." }),
        message(2, { body: "Sure. Arat Kilo gate tomorrow at 4?" }),
      ],
    });
    renderView();

    expect(screen.getByRole("heading", { name: "Hana M." })).toBeInTheDocument();
    expect(screen.getByText("Winter jacket, size M")).toBeInTheDocument();
    expect(screen.getByText("Give away")).toBeInTheDocument();
    expect(
      await screen.findByText("Sure. Arat Kilo gate tomorrow at 4?"),
    ).toBeInTheDocument();
    expect(messageList().getByText("You:", { exact: false })).toBeInTheDocument();
  });

  it("marks the conversation read when it opens with messages from the other user", async () => {
    api.pollMessages.mockResolvedValueOnce({ items: [message(1)] });
    renderView();
    await waitFor(() => expect(api.markConversationRead).toHaveBeenCalledWith(10));
  });

  it("does not mark read when only my own messages arrive", async () => {
    api.pollMessages.mockResolvedValueOnce({ items: [message(1, { sender_id: ME })] });
    renderView();
    await screen.findByText("message 1");
    expect(api.markConversationRead).not.toHaveBeenCalled();
  });

  it("polls for new messages within 10 seconds using the last seen id", async () => {
    // FR-SI-03: a message sent from a second browser appears within 10 s.
    expect(MESSAGE_POLL_MS).toBeLessThanOrEqual(10_000);
    api.pollMessages.mockResolvedValueOnce({ items: [message(4)] });
    renderView();
    await screen.findByText("message 4");

    api.pollMessages.mockResolvedValueOnce({
      items: [message(5, { body: "New one" })],
    });
    await tick(MESSAGE_POLL_MS);
    expect(await screen.findByText("New one")).toBeInTheDocument();
    expect(api.pollMessages).toHaveBeenLastCalledWith(10, 4);
  });

  it("keeps the send button disabled for empty or blank text", async () => {
    renderView();
    const send = screen.getByRole("button", { name: "Send" });
    expect(send).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "   " } });
    expect(send).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Hello" } });
    expect(send).toBeEnabled();
  });

  it("sends trimmed text and shows it without moving the poll cursor", async () => {
    api.pollMessages.mockResolvedValueOnce({ items: [message(1)] });
    renderView();
    await screen.findByText("message 1");

    api.sendMessage.mockResolvedValue(message(9, { sender_id: ME, body: "On my way" }));
    fireEvent.change(screen.getByLabelText("Message"), {
      target: { value: "  On my way  " },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("On my way")).toBeInTheDocument();
    expect(api.sendMessage).toHaveBeenCalledWith(10, "On my way");
    expect(screen.getByLabelText("Message")).toHaveValue("");

    // A message the other user sent just before mine (id 8) is still fetched.
    api.pollMessages.mockResolvedValueOnce({
      items: [message(8, { body: "Sent before yours" }), message(9, { sender_id: ME })],
    });
    await tick(MESSAGE_POLL_MS);
    expect(api.pollMessages).toHaveBeenLastCalledWith(10, 1);
    expect(await screen.findByText("Sent before yours")).toBeInTheDocument();
    expect(messageList().getAllByRole("listitem")).toHaveLength(3);
  });

  it("explains when the other user is not available", async () => {
    api.sendMessage.mockRejectedValue(
      new api.ApiError(403, "USER_NOT_AVAILABLE", "This user is not available."),
    );
    renderView();
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Hi" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This user is not available.",
    );
    expect(screen.getByLabelText("Message")).toHaveValue("Hi");
  });

  it("shows forbidden when the user is not a participant", async () => {
    api.pollMessages.mockRejectedValue(new api.ApiError(403, "FORBIDDEN", "No"));
    api.listConversations.mockResolvedValue({ items: [] });
    renderView({ conversation: undefined });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "You do not have access to this conversation.",
    );
    await tick(MESSAGE_POLL_MS * 2);
    expect(api.pollMessages).toHaveBeenCalledTimes(1);
  });

  it("shows Reconnecting after three failed polls in a row", async () => {
    api.pollMessages.mockRejectedValue(new api.ApiError(0, "NETWORK_ERROR", "offline"));
    renderView();
    await tick(0);
    await tick(MESSAGE_POLL_MS);
    expect(screen.queryByText("Reconnecting...")).not.toBeInTheDocument();
    await tick(MESSAGE_POLL_MS);
    expect(screen.getByText("Reconnecting...")).toBeInTheDocument();
  });

  it("shows message text as plain text", async () => {
    // NFR-SE-08: embedded scripts never run.
    api.pollMessages.mockResolvedValueOnce({
      items: [message(1, { body: '<img src=x onerror="alert(1)">' })],
    });
    const { container } = renderView();
    expect(
      await screen.findByText('<img src=x onerror="alert(1)">'),
    ).toBeInTheDocument();
    expect(container.querySelector("img[src='x']")).toBeNull();
  });

  it("looks up the header when opened from a link", async () => {
    api.listConversations.mockResolvedValue({ items: [conversation()] });
    renderView({ conversation: undefined });
    expect(await screen.findByRole("heading", { name: "Hana M." })).toBeInTheDocument();
  });
});
