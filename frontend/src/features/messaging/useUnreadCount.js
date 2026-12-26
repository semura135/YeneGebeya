import { useCallback, useEffect, useState } from "react";

import { unreadNotificationCount } from "./api";
import { UNREAD_POLL_MS } from "./constants";
import { usePolling } from "./usePolling";

export const NOTIFICATIONS_CHANGED = "yg:notifications-changed";

// Tells every unread badge on the page to refresh now, e.g. after the user
// marks notifications read, instead of waiting for the next 30 s poll.
export function announceNotificationsChanged() {
  window.dispatchEvent(new Event(NOTIFICATIONS_CHANGED));
}

// Unread notification count for the badge, polled every 30 s (brief, §8).
export function useUnreadCount({ enabled = true } = {}) {
  const [count, setCount] = useState(0);

  const refresh = useCallback(async () => {
    const result = await unreadNotificationCount();
    setCount(result.count);
  }, []);

  usePolling(refresh, UNREAD_POLL_MS, { enabled });

  useEffect(() => {
    if (!enabled) return undefined;
    const onChange = () => refresh().catch(() => {});
    window.addEventListener(NOTIFICATIONS_CHANGED, onChange);
    return () => window.removeEventListener(NOTIFICATIONS_CHANGED, onChange);
  }, [enabled, refresh]);

  return count;
}
