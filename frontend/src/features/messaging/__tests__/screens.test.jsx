import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";

import * as api from "../api";
import { ConversationList } from "../ConversationList";
import { MessageSellerButton } from "../MessageSellerButton";
import { NotificationList } from "../NotificationList";
import { UnreadBadge } from "../UnreadBadge";
import { announceNotificationsChanged } from "../useUnreadCount";
import { ME, conversation, message, page } from "../__fixtures__/data";

jest.mock("../api", () => {
  const actual = jest.requireActual("../api");
  return {
    ...actual,
    listConversations: jest.fn(),
    openConversation: jest.fn(),
    listNotifications: jest.fn(),
    readNotification: jest.fn(),
    readAllNotifications: jest.fn(),
    unreadNotificationCount: jest.fn(),
  };
});

beforeEach(() => {
  jest.resetAllMocks();
  api.unreadNotificationCount.mockResolvedValue({ count: 0 });
});

describe("ConversationList", () => {
  it("lists conversations with name, last message and unread count", async () => {
    api.listConversations.mockResolvedValue(
      page([
        conversation({
          id: 10,
          unread_count: 2,
          last_message: message(3, { body: "Great, I will pick you" }),
        }),
        conversation({
          id: 11,
          other_user: { id: 3, display_name: "Mimi T.", photo_url: null, area: null },
          last_message: message(4, { sender_id: ME, body: "Thank you!" }),
          unread_count: 0,
        }),
      ]),
    );
    const onOpen = jest.fn();
    render(<ConversationList currentUserId={ME} onOpenConversation={onOpen} />);

    const rows = await screen.findAllByRole("listitem");
    expect(rows).toHaveLength(2);
    expect(within(rows[0]).getByText("Hana M.")).toBeInTheDocument();
    expect(within(rows[0]).getByText("Great, I will pick you")).toBeInTheDocument();
    expect(within(rows[0]).getByLabelText("2 unread")).toHaveTextContent("2");
    expect(within(rows[1]).getByText("You: Thank you!")).toBeInTheDocument();
    expect(within(rows[1]).queryByLabelText(/unread/)).toBeNull();

    fireEvent.click(within(rows[1]).getByRole("button"));
    expect(onOpen).toHaveBeenCalledWith(expect.objectContaining({ id: 11 }));
  });

  it("says what to do when there are no conversations", async () => {
    api.listConversations.mockResolvedValue(page([]));
    render(<ConversationList currentUserId={ME} onOpenConversation={() => {}} />);
    expect(await screen.findByText("No messages yet")).toBeInTheDocument();
    expect(screen.getByText(/Message seller/)).toBeInTheDocument();
  });

  it("offers a retry when loading fails", async () => {
    api.listConversations.mockRejectedValueOnce(
      new api.ApiError(0, "NETWORK_ERROR", "x"),
    );
    api.listConversations.mockResolvedValueOnce(page([conversation()]));
    render(<ConversationList currentUserId={ME} onOpenConversation={() => {}} />);
    fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Hana M.")).toBeInTheDocument();
  });

  it("loads older conversations on request", async () => {
    api.listConversations
      .mockResolvedValueOnce(page([conversation({ id: 10 })], { total: 2 }))
      .mockResolvedValueOnce(
        page(
          [
            conversation({
              id: 9,
              other_user: {
                id: 4,
                display_name: "Abel K.",
                photo_url: null,
                area: null,
              },
            }),
          ],
          { page: 2, total: 2 },
        ),
      );
    render(<ConversationList currentUserId={ME} onOpenConversation={() => {}} />);
    fireEvent.click(
      await screen.findByRole("button", { name: "Show older conversations" }),
    );
    expect(await screen.findByText("Abel K.")).toBeInTheDocument();
    expect(api.listConversations).toHaveBeenLastCalledWith({ page: 2, pageSize: 20 });
    expect(
      screen.queryByRole("button", { name: "Show older conversations" }),
    ).toBeNull();
  });
});

describe("NotificationList", () => {
  const items = [
    {
      id: 2,
      type: "exchange_proposed",
      link: "/exchanges/4",
      is_read: false,
      created_at: "2026-12-21T10:00:00Z",
    },
    {
      id: 1,
      type: "message",
      link: "/messages/10",
      is_read: true,
      created_at: "2026-12-20T10:00:00Z",
    },
  ];

  it("lists notifications and opens one, marking it read", async () => {
    api.listNotifications.mockResolvedValue(page(items));
    api.readNotification.mockResolvedValue(null);
    const onNavigate = jest.fn();
    render(<NotificationList onNavigate={onNavigate} />);

    const unread = await screen.findByRole("button", {
      name: /Unread: You received an exchange offer/,
    });
    fireEvent.click(unread);
    await waitFor(() => expect(onNavigate).toHaveBeenCalledWith("/exchanges/4"));
    expect(api.readNotification).toHaveBeenCalledWith(2);
    expect(
      screen.getByRole("button", { name: /^You received an exchange offer/ }),
    ).toBeInTheDocument();
  });

  it("does not mark an already read notification again", async () => {
    api.listNotifications.mockResolvedValue(page(items));
    const onNavigate = jest.fn();
    render(<NotificationList onNavigate={onNavigate} />);
    fireEvent.click(
      await screen.findByRole("button", { name: /You have a new message/ }),
    );
    await waitFor(() => expect(onNavigate).toHaveBeenCalledWith("/messages/10"));
    expect(api.readNotification).not.toHaveBeenCalled();
  });

  it("marks all as read", async () => {
    api.listNotifications.mockResolvedValue(page(items));
    api.readAllNotifications.mockResolvedValue(null);
    render(<NotificationList onNavigate={() => {}} />);
    await screen.findByText("Unread:", { exact: false });
    const button = screen.getByRole("button", { name: "Mark all as read" });
    expect(button).toBeEnabled();
    fireEvent.click(button);
    await waitFor(() => expect(button).toBeDisabled());
    expect(screen.queryByText("Unread:", { exact: false })).toBeNull();
  });

  it("shows an empty state", async () => {
    api.listNotifications.mockResolvedValue(page([]));
    render(<NotificationList onNavigate={() => {}} />);
    expect(await screen.findByText("You are all caught up")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Mark all as read" })).toBeDisabled();
  });
});

describe("UnreadBadge", () => {
  it("shows the unread count and refreshes when notifications change", async () => {
    api.unreadNotificationCount.mockResolvedValueOnce({ count: 2 });
    render(<UnreadBadge onClick={() => {}} />);
    expect(
      await screen.findByRole("button", { name: "Alerts, 2 unread" }),
    ).toHaveTextContent("Alerts (2)");

    api.unreadNotificationCount.mockResolvedValueOnce({ count: 1 });
    await act(async () => announceNotificationsChanged());
    expect(await screen.findByText("Alerts (1)")).toBeInTheDocument();
  });

  it("shows a plain label with nothing unread", async () => {
    render(<UnreadBadge onClick={() => {}} />);
    expect(
      await screen.findByRole("button", { name: "Alerts, none unread" }),
    ).toHaveTextContent(/^Alerts$/);
  });
});

describe("MessageSellerButton", () => {
  it("asks guests to sign in", () => {
    const onRequireLogin = jest.fn();
    render(
      <MessageSellerButton
        listingId={5}
        isAuthenticated={false}
        onRequireLogin={onRequireLogin}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Message seller" }));
    expect(onRequireLogin).toHaveBeenCalled();
    expect(api.openConversation).not.toHaveBeenCalled();
  });

  it("opens the conversation for the listing", async () => {
    api.openConversation.mockResolvedValue(conversation());
    const onOpen = jest.fn();
    render(<MessageSellerButton listingId={5} isAuthenticated onOpen={onOpen} />);
    fireEvent.click(screen.getByRole("button", { name: "Message seller" }));
    await waitFor(() => expect(onOpen).toHaveBeenCalledWith(conversation()));
    expect(api.openConversation).toHaveBeenCalledWith(5);
  });

  it("is hidden when the server says the viewer cannot message", () => {
    const { container } = render(
      <MessageSellerButton listingId={5} isAuthenticated canMessage={false} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("explains a suspended owner", async () => {
    api.openConversation.mockRejectedValue(
      new api.ApiError(403, "USER_NOT_AVAILABLE", "This user is not available."),
    );
    render(<MessageSellerButton listingId={5} isAuthenticated onOpen={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "Message seller" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This user is not available.",
    );
  });
});
