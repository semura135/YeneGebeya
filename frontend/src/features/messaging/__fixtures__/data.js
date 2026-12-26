export const ME = 1;
export const OTHER = 2;

export function message(id, overrides = {}) {
  return {
    id,
    conversation_id: 10,
    sender_id: OTHER,
    body: `message ${id}`,
    sent_at: "2026-12-21T10:00:00Z",
    read_at: null,
    ...overrides,
  };
}

export function conversation(overrides = {}) {
  return {
    id: 10,
    other_user: { id: OTHER, display_name: "Hana M.", photo_url: null, area: "Bole" },
    listing: {
      id: 5,
      title: "Winter jacket, size M",
      type: "giveaway",
      price: null,
      status: "available",
      area: "Bole",
      category: "Clothing",
      thumb_url: null,
      created_at: "2026-12-20T10:00:00Z",
    },
    last_message: message(3),
    unread_count: 0,
    last_message_at: "2026-12-21T10:00:00Z",
    ...overrides,
  };
}

export function page(items, overrides = {}) {
  return { items, page: 1, page_size: 20, total: items.length, ...overrides };
}
