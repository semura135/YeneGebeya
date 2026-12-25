import "./Badge.css";

export default function Badge({ children, variant = "neutral", size = "medium", className = "" }) {
  return (
    <span className={["yg-badge", `yg-badge--${variant}`, `yg-badge--${size}`, className].filter(Boolean).join(" ")}>
      {children}
    </span>
  );
}
