// Messaging and notification calls, one function per operationId in
// docs/openapi.json (tag "messaging and notifications").
//
// Temporary until S5 generates the shared client in src/api/: then each
// function below becomes a one-line call to the generated client and the
// components stay unchanged. Request and response shapes follow the contract.

const settings = {
  baseUrl: "/api/v1",
  getToken: () => null,
  onUnauthorized: null,
};

// Called once by the app shell, e.g.
// configureMessagingApi({ baseUrl: import.meta.env.VITE_API_BASE_URL, getToken })
export function configureMessagingApi(options) {
  Object.assign(settings, options);
}

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

async function request(method, path, { query, body } = {}) {
  const url = new URL(`${settings.baseUrl}${path}`, window.location.origin);
  Object.entries(query ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null) url.searchParams.set(key, value);
  });
  const headers = { Accept: "application/json" };
  const token = settings.getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Could not reach the server.");
  }

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401) settings.onUnauthorized?.();
    const error = data?.error ?? {};
    throw new ApiError(
      response.status,
      error.code ?? "UNKNOWN_ERROR",
      error.message ?? "Something went wrong. Please try again.",
    );
  }
  return data;
}

export const listConversations = ({ page = 1, pageSize = 20 } = {}) =>
  request("GET", "/conversations", { query: { page, page_size: pageSize } });

export const openConversation = (listingId) =>
  request("POST", "/conversations", { body: { listing_id: listingId } });

export const pollMessages = (conversationId, afterId = 0) =>
  request("GET", `/conversations/${conversationId}/messages`, {
    query: { after_id: afterId },
  });

export const sendMessage = (conversationId, body) =>
  request("POST", `/conversations/${conversationId}/messages`, {
    body: { body },
  });

export const markConversationRead = (conversationId) =>
  request("POST", `/conversations/${conversationId}/read`);

export const listNotifications = ({ page = 1, pageSize = 20 } = {}) =>
  request("GET", "/notifications", { query: { page, page_size: pageSize } });

export const unreadNotificationCount = () =>
  request("GET", "/notifications/unread-count");

export const readNotification = (notificationId) =>
  request("POST", `/notifications/${notificationId}/read`);

export const readAllNotifications = () => request("POST", "/notifications/read-all");
