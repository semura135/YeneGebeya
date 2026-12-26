import { formatCount } from "./format";
import { useUnreadCount } from "./useUnreadCount";

// Entry point to the notification list with the unread count, as in the
// "Alerts (2)" header action of the Messages design (FR-SI-09).
export function UnreadBadge({ label = "Alerts", onClick, enabled = true }) {
  const count = useUnreadCount({ enabled });
  const accessibleName =
    count > 0 ? `${label}, ${count} unread` : `${label}, none unread`;

  return (
    <button
      type="button"
      className="yg-button yg-button--text"
      onClick={onClick}
      aria-label={accessibleName}
    >
      {count > 0 ? `${label} (${formatCount(count)})` : label}
    </button>
  );
}
