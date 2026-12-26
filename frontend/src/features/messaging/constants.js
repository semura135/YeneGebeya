// Timing and limits for the messaging screens.

// FR-SI-03: poll at least every 10 seconds while a conversation is open.
export const MESSAGE_POLL_MS = 5_000;
// Brief §8: refresh unread counts and the conversation list every 30 seconds.
export const UNREAD_POLL_MS = 30_000;
export const LIST_REFRESH_MS = 30_000;
// Matches MessageIn.body maxLength in docs/openapi.json.
export const MAX_MESSAGE_LENGTH = 2000;
// Matches the server's largest poll batch; a full batch means "ask again".
export const POLL_BATCH = 200;
