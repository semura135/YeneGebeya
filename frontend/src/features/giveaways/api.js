const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

async function request(path, options = {}, accessToken) {
  const headers = {
    "Content-Type": "application/json",
    ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    ...(options.headers || {}),
  };
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    credentials: "include",
    headers,
  });

  if (!response.ok) {
    let payload;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const message =
      payload?.error?.message ||
      payload?.detail?.error?.message ||
      `Request failed (${response.status})`;
    throw new Error(message);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const giveawayApi = {
  expressInterest(listingId, note, accessToken) {
    return request(
      `/listings/${listingId}/interest`,
      { method: "POST", body: JSON.stringify({ note: note || null }) },
      accessToken,
    );
  },
  withdrawInterest(listingId, accessToken) {
    return request(
      `/listings/${listingId}/interest`,
      { method: "DELETE" },
      accessToken,
    );
  },
  listInterests(listingId, accessToken) {
    return request(`/listings/${listingId}/interests`, { method: "GET" }, accessToken);
  },
  selectRecipient(listingId, userId, accessToken) {
    return request(
      `/listings/${listingId}/select-recipient`,
      { method: "POST", body: JSON.stringify({ user_id: userId }) },
      accessToken,
    );
  },
  handover(listingId, accessToken) {
    return request(
      `/listings/${listingId}/handover`,
      { method: "POST", body: "{}" },
      accessToken,
    );
  },
  cancelSelection(listingId, accessToken) {
    return request(
      `/listings/${listingId}/cancel-selection`,
      { method: "POST", body: "{}" },
      accessToken,
    );
  },
};
