const settings = {
  baseUrl: "/api/v1",
  onUnauthorized: null,
};

export function configureGiveawayApi(options) {
  Object.assign(settings, options);
}

export class GiveawayApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = "GiveawayApiError";
    this.status = status;
    this.code = code;
  }
}

async function request(method, path, accessToken, body) {
  const url = new URL(`${settings.baseUrl}${path}`, window.location.origin);

  const headers = {
    Accept: "application/json",
  };

  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  let response;

  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new GiveawayApiError(0, "NETWORK_ERROR", "Could not reach the server.");
  }

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) {
      settings.onUnauthorized?.();
    }

    const error = data?.error ?? {};

    throw new GiveawayApiError(
      response.status,
      error.code ?? "UNKNOWN_ERROR",
      error.message ?? "Something went wrong. Please try again.",
    );
  }

  return data;
}

function normalizeInterest(interest) {
  return {
    ...interest,
    user_id: interest.user?.id,
  };
}

export const giveawayApi = {
  async expressInterest(listingId, note, accessToken) {
    const result = await request(
      "POST",
      `/listings/${listingId}/interest`,
      accessToken,
      { note: note || null },
    );

    return normalizeInterest(result);
  },

  withdrawInterest(listingId, accessToken) {
    return request("DELETE", `/listings/${listingId}/interest`, accessToken);
  },

  async listInterests(listingId, accessToken) {
    const result = await request(
      "GET",
      `/listings/${listingId}/interests`,
      accessToken,
    );

    return result.map(normalizeInterest);
  },

  selectRecipient(listingId, userId, accessToken) {
    return request("POST", `/listings/${listingId}/select-recipient`, accessToken, {
      user_id: userId,
    });
  },

  handover(listingId, accessToken) {
    return request("POST", `/listings/${listingId}/handover`, accessToken);
  },

  cancelSelection(listingId, accessToken) {
    return request("POST", `/listings/${listingId}/cancel-selection`, accessToken);
  },
};
