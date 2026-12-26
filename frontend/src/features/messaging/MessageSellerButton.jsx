import { useState } from "react";

import { openConversation } from "./api";
import { colors } from "./styles";

const ERROR_TEXT = {
  USER_NOT_AVAILABLE: "This user is not available.",
  FORBIDDEN: "This is your own listing.",
  NOT_FOUND: "This listing is no longer available.",
};

// Slot for the listing detail page (FR-MP-07). Starts or reopens the private
// conversation with the listing's owner. Guests get the login prompt and come
// back to the same listing afterwards (FR-MP-06), handled by onRequireLogin.
//
// Props:
//   listingId       the listing shown on the page
//   canMessage      viewer_actions.can_message from the listing detail
//   isAuthenticated whether a user is signed in
//   onOpen          called with the ConversationOut to show
//   onRequireLogin  called when a guest presses the button
export function MessageSellerButton({
  listingId,
  canMessage = true,
  isAuthenticated,
  onOpen,
  onRequireLogin,
  label = "Message seller",
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (isAuthenticated && !canMessage) return null;

  const handleClick = async () => {
    if (!isAuthenticated) {
      onRequireLogin?.();
      return;
    }
    setBusy(true);
    setError("");
    try {
      const conversation = await openConversation(listingId);
      onOpen?.(conversation);
    } catch (err) {
      setError(ERROR_TEXT[err.code] ?? "Could not open the chat. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <button
        type="button"
        className="yg-button yg-button--primary"
        onClick={handleClick}
        disabled={busy}
        aria-busy={busy}
      >
        {busy ? "Opening chat..." : label}
      </button>
      {error && (
        <p role="alert" style={{ color: colors.error, margin: "8px 0 0" }}>
          {error}
        </p>
      )}
    </div>
  );
}
