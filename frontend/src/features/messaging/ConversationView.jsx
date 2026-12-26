import { useCallback, useEffect, useRef, useState } from "react";

import {
  listConversations,
  markConversationRead,
  pollMessages,
  sendMessage,
} from "./api";
import { MAX_MESSAGE_LENGTH, MESSAGE_POLL_MS, POLL_BATCH } from "./constants";
import { LISTING_TYPES, formatClock } from "./format";
import * as s from "./styles";
import { announceNotificationsChanged } from "./useUnreadCount";
import { usePolling } from "./usePolling";

const STATUS_TEXT = { reserved: "Reserved", unavailable: "No longer available" };

function ListingSummary({ listing }) {
  const type = LISTING_TYPES[listing.type];
  return (
    <div style={s.card}>
      {listing.thumb_url ? (
        <img src={listing.thumb_url} alt="" style={s.thumb} />
      ) : (
        <span aria-hidden="true" style={s.thumb} />
      )}
      <span style={{ minWidth: 0 }}>
        <strong style={{ ...s.ellipsis, display: "block" }}>{listing.title}</strong>
        <span
          className="yg-badge"
          style={{
            display: "inline-block",
            marginTop: 6,
            padding: "2px 10px",
            borderRadius: 8,
            background: type?.background,
            color: type?.color,
            fontWeight: 600,
          }}
        >
          {type?.label ?? listing.type}
        </span>
        {STATUS_TEXT[listing.status] && (
          <span style={{ marginLeft: 8, color: s.colors.muted }}>
            {STATUS_TEXT[listing.status]}
          </span>
        )}
      </span>
    </div>
  );
}

// Chat screen (FR-SI-01, 03, 04). Render it with key={conversationId} so a
// different conversation starts from a clean state.
//
// Props:
//   conversationId  id of the conversation to show
//   conversation    ConversationOut, when the caller already has it (from the
//                   list or from MessageSellerButton); otherwise it is looked
//                   up among the user's recent conversations for the header
//   currentUserId   id of the signed-in user
//   onBack          back navigation
//   headerAction    optional element for the header, e.g. the report button
export function ConversationView({
  conversationId,
  conversation: initialConversation,
  currentUserId,
  onBack,
  headerAction,
}) {
  const [conversation, setConversation] = useState(initialConversation ?? null);
  const [messages, setMessages] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [blocked, setBlocked] = useState(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState("");
  // Highest id received by polling. Messages this user sends do not move it,
  // so a message the other user sent just before is never skipped.
  const lastPolledId = useRef(0);
  const endRef = useRef(null);

  const addMessages = useCallback((incoming) => {
    if (incoming.length === 0) return;
    setMessages((current) => {
      const byId = new Map(current.map((m) => [m.id, m]));
      incoming.forEach((m) => byId.set(m.id, m));
      return [...byId.values()].sort((a, b) => a.id - b.id);
    });
  }, []);

  const poll = useCallback(async () => {
    try {
      let batch;
      let fromOther = false;
      do {
        batch = (await pollMessages(conversationId, lastPolledId.current)).items;
        if (batch.length > 0) lastPolledId.current = batch[batch.length - 1].id;
        addMessages(batch);
        fromOther ||= batch.some((m) => m.sender_id !== currentUserId);
      } while (batch.length >= POLL_BATCH);
      setLoaded(true);
      // The conversation is open and visible, so new messages are read.
      if (fromOther) {
        markConversationRead(conversationId)
          .then(announceNotificationsChanged)
          .catch(() => {});
      }
    } catch (err) {
      if (err.status === 403) setBlocked("forbidden");
      if (err.status === 404) setBlocked("not_found");
      throw err;
    }
  }, [conversationId, currentUserId, addMessages]);

  const { reconnecting } = usePolling(poll, MESSAGE_POLL_MS, {
    enabled: !blocked,
  });

  useEffect(() => {
    if (conversation) return;
    let active = true;
    listConversations({ page: 1, pageSize: 100 })
      .then((result) => {
        const found = result.items.find((c) => c.id === conversationId);
        if (active && found) setConversation(found);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [conversation, conversationId]);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: "end" });
  }, [messages.length]);

  const text = draft.trim();
  const canSend = text.length > 0 && !sending;

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!canSend) return;
    setSending(true);
    setSendError("");
    try {
      addMessages([await sendMessage(conversationId, text)]);
      setDraft("");
    } catch (err) {
      if (err.code === "USER_NOT_AVAILABLE") {
        setSendError("This user is not available.");
      } else if (err.code === "VALIDATION_ERROR") {
        setSendError(err.message);
      } else {
        setSendError("Message not sent. Please try again.");
      }
    } finally {
      setSending(false);
    }
  };

  const otherName = conversation?.other_user.display_name ?? "Conversation";

  if (blocked) {
    return (
      <section style={s.page}>
        <header style={s.header}>
          <BackButton onBack={onBack} />
          <h1 style={{ margin: 0, fontSize: 20 }}>Messages</h1>
        </header>
        <p role="alert" style={{ padding: 16 }}>
          {blocked === "forbidden"
            ? "You do not have access to this conversation."
            : "This conversation does not exist."}
        </p>
      </section>
    );
  }

  return (
    <section
      style={{ ...s.page, height: "100%" }}
      aria-label={`Chat with ${otherName}`}
    >
      <header style={s.header}>
        <BackButton onBack={onBack} />
        <h1 style={{ ...s.ellipsis, margin: 0, fontSize: 20, flex: 1 }}>{otherName}</h1>
        {headerAction}
      </header>

      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: 16,
          display: "flex",
          flexDirection: "column",
          gap: 12,
        }}
      >
        {conversation?.listing && <ListingSummary listing={conversation.listing} />}
        <p style={{ ...s.notice, margin: 0 }}>
          Your phone number stays private. Agree a public place to meet.
        </p>

        {reconnecting && (
          <p role="status" style={{ color: s.colors.muted, textAlign: "center" }}>
            Reconnecting...
          </p>
        )}
        {!loaded && !reconnecting && <p role="status">Loading messages...</p>}
        {loaded && messages.length === 0 && (
          <p style={{ color: s.colors.muted, textAlign: "center" }}>
            Say hello and ask about the item.
          </p>
        )}

        <ol
          aria-label="Messages"
          aria-live="polite"
          style={{
            listStyle: "none",
            margin: "auto 0 0",
            padding: 0,
            display: "flex",
            flexDirection: "column",
            gap: 10,
          }}
        >
          {messages.map((message) => {
            const mine = message.sender_id === currentUserId;
            return (
              <li key={message.id} style={s.bubble(mine)}>
                <span style={s.visuallyHidden}>
                  {mine ? "You: " : `${otherName}: `}
                </span>
                {message.body}
                <time
                  dateTime={message.sent_at}
                  style={{
                    display: "block",
                    fontSize: 12,
                    opacity: 0.75,
                    marginTop: 4,
                  }}
                >
                  {formatClock(message.sent_at)}
                </time>
              </li>
            );
          })}
        </ol>
        <div ref={endRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        style={{
          ...s.header,
          borderTop: `1px solid ${s.colors.border}`,
          borderBottom: 0,
          flexWrap: "wrap",
        }}
      >
        <label htmlFor="message-input" style={s.visuallyHidden}>
          Message
        </label>
        <input
          id="message-input"
          className="yg-input"
          type="text"
          value={draft}
          maxLength={MAX_MESSAGE_LENGTH}
          placeholder="Write a message"
          autoComplete="off"
          onChange={(event) => setDraft(event.target.value)}
          style={{ flex: 1, minWidth: 0 }}
        />
        <button
          type="submit"
          className="yg-button yg-button--primary"
          disabled={!canSend}
        >
          {sending ? "Sending..." : "Send"}
        </button>
        {draft.length > MAX_MESSAGE_LENGTH - 200 && (
          <span style={{ width: "100%", fontSize: 12, color: s.colors.muted }}>
            {draft.length}/{MAX_MESSAGE_LENGTH}
          </span>
        )}
        {sendError && (
          <p role="alert" style={{ width: "100%", margin: 0, color: s.colors.error }}>
            {sendError}
          </p>
        )}
      </form>
    </section>
  );
}

function BackButton({ onBack }) {
  if (!onBack) return null;
  return (
    <button type="button" className="yg-button yg-button--icon" onClick={onBack}>
      <span aria-hidden="true">←</span>
      <span style={s.visuallyHidden}>Back</span>
    </button>
  );
}
