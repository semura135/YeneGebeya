import { useCallback, useState } from "react";

import { listConversations } from "./api";
import { LIST_REFRESH_MS } from "./constants";
import { formatCount, formatRelativeTime, initialOf } from "./format";
import * as s from "./styles";
import { UnreadBadge } from "./UnreadBadge";
import { usePolling } from "./usePolling";

const PAGE_SIZE = 20;

// Newest page first; older conversations already loaded keep their order.
function mergeFirstPage(current, firstPage) {
  const fresh = new Set(firstPage.map((c) => c.id));
  return [...firstPage, ...current.filter((c) => !fresh.has(c.id))];
}

function Avatar({ user }) {
  if (user.photo_url) {
    return <img src={user.photo_url} alt="" style={s.avatar} />;
  }
  return (
    <span aria-hidden="true" style={s.avatar}>
      {initialOf(user.display_name)}
    </span>
  );
}

function ConversationRow({ conversation, currentUserId, onOpen }) {
  const { other_user: other, last_message: last, unread_count: unread } = conversation;
  const preview = last
    ? `${last.sender_id === currentUserId ? "You: " : ""}${last.body}`
    : "No messages yet";

  return (
    <li>
      <button type="button" style={s.card} onClick={() => onOpen(conversation)}>
        <Avatar user={other} />
        <span style={{ flex: 1, minWidth: 0 }}>
          <span style={{ display: "flex", gap: 8, justifyContent: "space-between" }}>
            <strong style={s.ellipsis}>{other.display_name}</strong>
            <span style={{ color: s.colors.muted, fontSize: 14, flex: "none" }}>
              {formatRelativeTime(conversation.last_message_at)}
            </span>
          </span>
          <span
            style={{
              ...s.ellipsis,
              display: "block",
              color: unread ? s.colors.text : s.colors.muted,
              fontWeight: unread ? 600 : 400,
            }}
          >
            {preview}
          </span>
          {conversation.listing && (
            <span style={{ ...s.ellipsis, display: "block", fontSize: 13 }}>
              {conversation.listing.title}
            </span>
          )}
        </span>
        {unread > 0 && (
          <span style={s.unreadDot} aria-label={`${unread} unread`}>
            {formatCount(unread)}
          </span>
        )}
      </button>
    </li>
  );
}

// Messages screen (FR-SI-02): the user's conversations, most recent first,
// with the other user's name, last message and unread count.
export function ConversationList({
  currentUserId,
  onOpenConversation,
  onOpenNotifications,
  onBack,
}) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const result = await listConversations({ page: 1, pageSize: PAGE_SIZE });
      setItems((current) => mergeFirstPage(current, result.items));
      setTotal(result.total);
      setStatus("ready");
    } catch (err) {
      setStatus((current) => (current === "loading" ? "error" : current));
      throw err;
    }
  }, []);

  const { reconnecting } = usePolling(refresh, LIST_REFRESH_MS);

  const loadMore = async () => {
    setLoadingMore(true);
    try {
      const result = await listConversations({ page: page + 1, pageSize: PAGE_SIZE });
      setItems((current) => {
        const known = new Set(current.map((c) => c.id));
        return [...current, ...result.items.filter((c) => !known.has(c.id))];
      });
      setTotal(result.total);
      setPage(page + 1);
    } catch {
      // The button stays available to try again.
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <section style={s.page} aria-labelledby="messages-title">
      <header style={{ ...s.header, background: "transparent", borderBottom: 0 }}>
        {onBack && (
          <button type="button" className="yg-button yg-button--icon" onClick={onBack}>
            <span aria-hidden="true">←</span>
            <span style={s.visuallyHidden}>Back</span>
          </button>
        )}
        <h1 id="messages-title" style={{ margin: 0, fontSize: 24, flex: 1 }}>
          Messages
        </h1>
        {onOpenNotifications && <UnreadBadge onClick={onOpenNotifications} />}
      </header>

      <div style={{ padding: "8px 16px 16px" }}>
        {reconnecting && (
          <p role="status" style={{ color: s.colors.muted }}>
            Reconnecting...
          </p>
        )}

        {status === "loading" && <p role="status">Loading your messages...</p>}

        {status === "error" && (
          <div role="alert">
            <p>Could not load your messages.</p>
            <button
              type="button"
              className="yg-button"
              onClick={() => {
                setStatus("loading");
                refresh().catch(() => {});
              }}
            >
              Try again
            </button>
          </div>
        )}

        {status === "ready" && items.length === 0 && (
          <div style={{ textAlign: "center", padding: "48px 16px" }}>
            <h2 style={{ fontSize: 18 }}>No messages yet</h2>
            <p style={{ color: s.colors.muted }}>
              Open a listing and tap “Message seller” to start a conversation.
            </p>
          </div>
        )}

        {items.length > 0 && (
          <ul
            style={{
              listStyle: "none",
              margin: 0,
              padding: 0,
              display: "grid",
              gap: 12,
            }}
          >
            {items.map((conversation) => (
              <ConversationRow
                key={conversation.id}
                conversation={conversation}
                currentUserId={currentUserId}
                onOpen={onOpenConversation}
              />
            ))}
          </ul>
        )}

        {items.length < total && (
          <button
            type="button"
            className="yg-button"
            onClick={loadMore}
            disabled={loadingMore}
            style={{ marginTop: 16 }}
          >
            {loadingMore ? "Loading..." : "Show older conversations"}
          </button>
        )}
      </div>
    </section>
  );
}
