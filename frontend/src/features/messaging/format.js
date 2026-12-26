// Display helpers for the messaging screens.

const MINUTE = 60 * 1000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

// "now", "5 min", "3 h", "Yesterday", then a short date, as in the designs.
export function formatRelativeTime(isoString, now = new Date()) {
  const date = new Date(isoString);
  const elapsed = now - date;
  if (Number.isNaN(elapsed)) return "";
  if (elapsed < MINUTE) return "now";
  if (elapsed < HOUR) return `${Math.floor(elapsed / MINUTE)} min`;

  const startOfToday = new Date(now);
  startOfToday.setHours(0, 0, 0, 0);
  if (date >= startOfToday) return `${Math.floor(elapsed / HOUR)} h`;
  if (date >= new Date(startOfToday - DAY)) return "Yesterday";
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

export function formatClock(isoString) {
  return new Date(isoString).toLocaleTimeString(undefined, {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function initialOf(name) {
  return (name ?? "?").trim().charAt(0).toUpperCase() || "?";
}

export function formatCount(count) {
  return count > 99 ? "99+" : String(count);
}

// Listing type is always shown as text plus colour (brief, section 9).
export const LISTING_TYPES = {
  sale: { label: "For sale", background: "#FBE7DF", color: "#9A3412" },
  giveaway: { label: "Give away", background: "#DDEFE9", color: "#14614A" },
  exchange: { label: "Exchange", background: "#E3EAF8", color: "#294B8F" },
};

export const NOTIFICATION_TEXT = {
  message: "You have a new message",
  giveaway_interest: "Someone is interested in your giveaway",
  giveaway_selected: "You were selected to receive a giveaway",
  giveaway_handed_over: "A giveaway was marked as handed over",
  exchange_proposed: "You received an exchange offer",
  exchange_accepted: "Your exchange offer was accepted",
  exchange_rejected: "Your exchange offer was declined",
  exchange_withdrawn: "An exchange offer to you was withdrawn",
  exchange_closed: "Your exchange offer was closed because another was accepted",
  exchange_completed: "An exchange was completed",
  exchange_cancelled: "An exchange was cancelled",
  comment: "Someone commented on your content",
  content_removed: "A moderator removed your content",
  account_suspended: "Your account was suspended",
  account_reinstated: "Your account was reinstated",
};

export function notificationText(type) {
  return NOTIFICATION_TEXT[type] ?? "You have a new notification";
}
