import {
  formatCount,
  formatRelativeTime,
  initialOf,
  notificationText,
} from "../format";

describe("format helpers", () => {
  const now = new Date(2026, 11, 21, 15, 0, 0);

  it.each([
    [new Date(2026, 11, 21, 14, 59, 30), "now"],
    [new Date(2026, 11, 21, 14, 58, 0), "2 min"],
    [new Date(2026, 11, 21, 14, 0, 0), "1 h"],
    [new Date(2026, 11, 20, 23, 0, 0), "Yesterday"],
  ])("formats %s as %s", (date, expected) => {
    expect(formatRelativeTime(date.toISOString(), now)).toBe(expected);
  });

  it("caps large counts", () => {
    expect(formatCount(7)).toBe("7");
    expect(formatCount(120)).toBe("99+");
  });

  it("uses the first letter for avatars", () => {
    expect(initialOf(" hana")).toBe("H");
    expect(initialOf("")).toBe("?");
  });

  it("describes every notification type and falls back for new ones", () => {
    expect(notificationText("exchange_proposed")).toBe(
      "You received an exchange offer",
    );
    expect(notificationText("something_new")).toBe("You have a new notification");
  });
});
