import {
  ApiError,
  configureMessagingApi,
  listConversations,
  markConversationRead,
  sendMessage,
} from "../api";

function respond(status, body) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () =>
      body === undefined ? Promise.reject(new Error()) : Promise.resolve(body),
  });
}

describe("messaging api", () => {
  let onUnauthorized;

  beforeEach(() => {
    onUnauthorized = jest.fn();
    globalThis.fetch = jest.fn();
    configureMessagingApi({
      baseUrl: "http://api.test/api/v1",
      getToken: () => "token-123",
      onUnauthorized,
    });
  });

  it("sends the bearer token and contract query names", async () => {
    fetch.mockReturnValue(respond(200, { items: [], page: 2, page_size: 5, total: 0 }));
    await listConversations({ page: 2, pageSize: 5 });

    const [url, init] = fetch.mock.calls[0];
    expect(String(url)).toBe("http://api.test/api/v1/conversations?page=2&page_size=5");
    expect(init.method).toBe("GET");
    expect(init.headers.Authorization).toBe("Bearer token-123");
  });

  it("posts JSON bodies", async () => {
    fetch.mockReturnValue(respond(201, { id: 1 }));
    await sendMessage(7, "Hello");
    const [url, init] = fetch.mock.calls[0];
    expect(String(url)).toBe("http://api.test/api/v1/conversations/7/messages");
    expect(JSON.parse(init.body)).toEqual({ body: "Hello" });
    expect(init.headers["Content-Type"]).toBe("application/json");
  });

  it("returns null for 204 responses", async () => {
    fetch.mockReturnValue(respond(204));
    await expect(markConversationRead(7)).resolves.toBeNull();
  });

  it("turns the error envelope into an ApiError", async () => {
    fetch.mockReturnValue(
      respond(403, {
        error: { code: "USER_NOT_AVAILABLE", message: "This user is not available." },
      }),
    );
    const error = await sendMessage(7, "Hi").catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 403,
      code: "USER_NOT_AVAILABLE",
      message: "This user is not available.",
    });
  });

  it("reports signed-out responses", async () => {
    fetch.mockReturnValue(
      respond(401, { error: { code: "UNAUTHORIZED", message: "x" } }),
    );
    await expect(listConversations()).rejects.toMatchObject({ status: 401 });
    expect(onUnauthorized).toHaveBeenCalled();
  });

  it("reports network failures", async () => {
    fetch.mockRejectedValue(new TypeError("offline"));
    await expect(listConversations()).rejects.toMatchObject({
      status: 0,
      code: "NETWORK_ERROR",
    });
  });
});
