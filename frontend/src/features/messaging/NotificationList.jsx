import { useCallback, useEffect, useState } from "react";

import { listNotifications, readAllNotifications, readNotification } from "./api";
import { formatRelativeTime, notificationText } from "./format";
import * as s from "./styles";
import { announceNotificationsChanged } from "./useUnreadCount";

const PAGE_SIZE = 20;

// Notification list (FR-SI-09): newest first, unread ones highlighted, mark
// one read by opening it, or mark all read.
//
// Props:
//   onNavigate  called with the notification's in-app link, e.g. /messages/7
//   onBack      back navigation
export function NotificationList({ onNavigate, onBack }) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("loading");
  const [actionError, setActionError] = useState("");

  const applyPage = useCallback((result, pageNo) => {
    setItems((current) => {
      if (pageNo === 1) return result.items;
      const known = new Set(current.map((n) => n.id));
      return [...current, ...result.items.filter((n) => !known.has(n.id))];
    });
    setTotal(result.total);
    setPage(pageNo);
  }, []);

  const load = useCallback(
    async (pageNo) => {
      applyPage(await listNotifications({ page: pageNo, pageSize: PAGE_SIZE }), pageNo);
    },
    [applyPage],
  );

  useEffect(() => {
    let active = true;
    listNotifications({ page: 1, pageSize: PAGE_SIZE })
      .then((result) => {
        if (!active) return;
        applyPage(result, 1);
        setStatus("ready");
      })
      .catch(() => active && setStatus("error"));
    return () => {
      active = false;
    };
  }, [applyPage]);

  const markLocallyRead = (ids) =>
    setItems((current) =>
      current.map((n) =>
        ids === "all" || ids.includes(n.id) ? { ...n, is_read: true } : n,
      ),
    );

  const openNotification = async (notification) => {
    setActionError("");
    if (!notification.is_read) {
      try {
        await readNotification(notification.id);
        markLocallyRead([notification.id]);
        announceNotificationsChanged();
      } catch {
        // Still open the item; it can be marked read again later.
      }
    }
    onNavigate?.(notification.link);
  };

  const markAllRead = async () => {
    setActionError("");
    try {
      await readAllNotifications();
      markLocallyRead("all");
      announceNotificationsChanged();
    } catch {
      setActionError("Could not mark notifications as read. Please try again.");
    }
  };

  const hasUnread = items.some((n) => !n.is_read);

  return (
    <section style={s.page} aria-labelledby="notifications-title">
      <header style={{ ...s.header, background: "transparent", borderBottom: 0 }}>
        {onBack && (
          <button type="button" className="yg-button yg-button--icon" onClick={onBack}>
            <span aria-hidden="true">←</span>
            <span style={s.visuallyHidden}>Back</span>
          </button>
        )}
        <h1 id="notifications-title" style={{ margin: 0, fontSize: 24, flex: 1 }}>
          Notifications
        </h1>
        <button
          type="button"
          className="yg-button yg-button--text"
          onClick={markAllRead}
          disabled={!hasUnread}
        >
          Mark all as read
        </button>
      </header>

      <div style={{ padding: "8px 16px 16px" }}>
        {actionError && (
          <p role="alert" style={{ color: s.colors.error }}>
            {actionError}
          </p>
        )}
        {status === "loading" && <p role="status">Loading notifications...</p>}
        {status === "error" && (
          <div role="alert">
            <p>Could not load your notifications.</p>
            <button
              type="button"
              className="yg-button"
              onClick={() => {
                setStatus("loading");
                load(1)
                  .then(() => setStatus("ready"))
                  .catch(() => setStatus("error"));
              }}
            >
              Try again
            </button>
          </div>
        )}
        {status === "ready" && items.length === 0 && (
          <div style={{ textAlign: "center", padding: "48px 16px" }}>
            <h2 style={{ fontSize: 18 }}>You are all caught up</h2>
            <p style={{ color: s.colors.muted }}>
              New messages, offers, giveaway updates and comments will appear here.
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
              gap: 8,
            }}
          >
            {items.map((notification) => (
              <li key={notification.id}>
                <button
                  type="button"
                  style={{
                    ...s.card,
                    padding: 14,
                    borderColor: notification.is_read
                      ? s.colors.border
                      : s.colors.accent,
                  }}
                  onClick={() => openNotification(notification)}
                >
                  <span
                    aria-hidden="true"
                    style={{
                      flex: "0 0 10px",
                      height: 10,
                      borderRadius: "50%",
                      background: notification.is_read
                        ? "transparent"
                        : s.colors.accent,
                    }}
                  />
                  <span style={{ flex: 1, minWidth: 0 }}>
                    {!notification.is_read && (
                      <span style={s.visuallyHidden}>Unread: </span>
                    )}
                    <span
                      style={{
                        display: "block",
                        fontWeight: notification.is_read ? 400 : 600,
                      }}
                    >
                      {notificationText(notification.type)}
                    </span>
                    <span style={{ fontSize: 13, color: s.colors.muted }}>
                      {formatRelativeTime(notification.created_at)}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}

        {items.length < total && (
          <button
            type="button"
            className="yg-button"
            style={{ marginTop: 16 }}
            onClick={() => load(page + 1).catch(() => {})}
          >
            Show older notifications
          </button>
        )}
      </div>
    </section>
  );
}
