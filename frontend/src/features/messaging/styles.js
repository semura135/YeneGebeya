// Layout styles for the messaging screens, taken from the Figma exports
// (4 Chat, 10 Messages). Buttons, badges and form fields stay unstyled here:
// they switch to the shared src/ui components (D1) when those are merged.

export const colors = {
  page: "#F8F5F0",
  surface: "#FFFFFF",
  border: "#E7E1D8",
  text: "#1F1F1F",
  muted: "#5F5A54",
  accent: "#B5401F",
  accentText: "#FFFFFF",
  avatar: "#ECE7DE",
  notice: "#FDF4E1",
  noticeBorder: "#F1DDAE",
  noticeText: "#6B4E12",
  error: "#A32020",
};

export const page = {
  display: "flex",
  flexDirection: "column",
  minHeight: "100%",
  maxWidth: 720,
  margin: "0 auto",
  background: colors.page,
  color: colors.text,
  boxSizing: "border-box",
};

export const header = {
  display: "flex",
  alignItems: "center",
  gap: 12,
  padding: "12px 16px",
  background: colors.surface,
  borderBottom: `1px solid ${colors.border}`,
};

export const card = {
  display: "flex",
  alignItems: "center",
  gap: 12,
  width: "100%",
  padding: 16,
  background: colors.surface,
  border: `1px solid ${colors.border}`,
  borderRadius: 16,
  textAlign: "left",
  color: "inherit",
  font: "inherit",
  boxSizing: "border-box",
};

export const avatar = {
  flex: "0 0 44px",
  width: 44,
  height: 44,
  borderRadius: "50%",
  background: colors.avatar,
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  fontWeight: 700,
  objectFit: "cover",
};

export const thumb = {
  flex: "0 0 48px",
  width: 48,
  height: 48,
  borderRadius: 10,
  background: "#DDEFE9",
  objectFit: "cover",
};

export const ellipsis = {
  overflow: "hidden",
  textOverflow: "ellipsis",
  whiteSpace: "nowrap",
  minWidth: 0,
};

export const unreadDot = {
  minWidth: 24,
  height: 24,
  padding: "0 6px",
  borderRadius: 12,
  background: colors.accent,
  color: colors.accentText,
  fontSize: 13,
  fontWeight: 700,
  display: "inline-flex",
  alignItems: "center",
  justifyContent: "center",
  boxSizing: "border-box",
};

export const notice = {
  padding: "12px 16px",
  borderRadius: 12,
  background: colors.notice,
  border: `1px solid ${colors.noticeBorder}`,
  color: colors.noticeText,
};

export function bubble(mine) {
  return {
    alignSelf: mine ? "flex-end" : "flex-start",
    maxWidth: "80%",
    padding: "10px 14px",
    borderRadius: 18,
    borderBottomRightRadius: mine ? 4 : 18,
    borderBottomLeftRadius: mine ? 18 : 4,
    background: mine ? colors.accent : colors.surface,
    color: mine ? colors.accentText : colors.text,
    border: mine ? "none" : `1px solid ${colors.border}`,
    whiteSpace: "pre-wrap",
    overflowWrap: "anywhere",
  };
}

export const visuallyHidden = {
  position: "absolute",
  width: 1,
  height: 1,
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap",
};
