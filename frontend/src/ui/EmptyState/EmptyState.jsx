import "./EmptyState.css";

export default function EmptyState({
  title,
  description,
  icon,
  action,
  secondaryAction,
  className = "",
}) {
  return (
    <section className={["yg-empty-state", className].filter(Boolean).join(" ")}>
      {icon ? (
        <div className="yg-empty-state__icon" aria-hidden="true">
          {icon}
        </div>
      ) : null}
      {title ? <h2 className="yg-empty-state__title">{title}</h2> : null}
      {description ? <p className="yg-empty-state__description">{description}</p> : null}
      {action || secondaryAction ? (
        <div className="yg-empty-state__actions">
          {action}
          {secondaryAction}
        </div>
      ) : null}
    </section>
  );
}
