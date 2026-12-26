# Messaging feature (frontend)

Owner: Yostina. Task Y4. Requirements: FR-MP-07, FR-SI-01 to 04, FR-SI-09. Designs: `pages_png/4 Chat.png` and `pages_png/10 Messages.png`.

Import from `src/features/messaging` only:

| Export                    | Where it goes                      | Props                                                                                                                    |
| ------------------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `MessageSellerButton`     | Listing detail slot (Lawgaw, M3)   | `listingId`, `canMessage` (`viewer_actions.can_message`), `isAuthenticated`, `onOpen(conversation)`, `onRequireLogin()`  |
| `ConversationList`        | Messages screen, "Chats" tab       | `currentUserId`, `onOpenConversation(conversation)`, `onOpenNotifications()`, `onBack()`                                 |
| `ConversationView`        | Chat screen, route `/messages/:id` | `conversationId`, `conversation` (optional), `currentUserId`, `onBack()`, `headerAction` (for example the report button) |
| `NotificationList`        | Notifications screen               | `onNavigate(link)`, `onBack()`                                                                                           |
| `UnreadBadge`             | App bar or tab bar                 | `label` (default "Alerts"), `onClick()`                                                                                  |
| `useUnreadCount()`        | Any custom badge                   | returns the unread notification count                                                                                    |
| `configureMessagingApi()` | App start-up                       | `baseUrl`, `getToken()`, `onUnauthorized()`                                                                              |

Render `ConversationView` with `key={conversationId}` so each conversation starts with a clean state. Pass the `conversation` object when you have it, from the list or from `MessageSellerButton`. Without it, the header is looked up among the user's 100 most recent conversations, because the contract has no single-conversation endpoint.

Notification links are in-app paths: `/messages/{id}` for conversations, and the routes other modules pass to `notify()` for their items. `NotificationList` hands the link to `onNavigate`.

## Behaviour

- An open conversation polls every 5 seconds with `after_id` (FR-SI-03). It marks messages read when new ones from the other user arrive while it is visible (FR-SI-04). Polling pauses while the browser tab is hidden.
- After 3 failed polls in a row the screen shows "Reconnecting..." and keeps retrying (SRS 3.2.6.5).
- The send button stays disabled for empty or blank text. A suspended user shows "This user is not available."
- The unread badge polls every 30 seconds and refreshes at once when notifications are marked read on the same page.
- All user text is rendered as React text, never as HTML (NFR-SE-08).

## Temporary pieces

- `api.js` calls the API with `fetch`, following the shapes in `docs/openapi.json`, until S5 generates `src/api/`. Then each function becomes a call to the generated client.
- Buttons, badges and inputs use `yg-button`, `yg-badge` and `yg-input` class names without custom styling. They switch to the `src/ui` components (D1) when those are merged. `styles.js` holds only the layout taken from the designs.

## Tests

```bash
cd frontend
npm test -- src/features/messaging
```
