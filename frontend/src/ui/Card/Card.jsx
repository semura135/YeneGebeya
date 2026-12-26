import "./Card.css";
import { Children, isValidElement } from "react";

export default function Card({
  children,
  as,
  variant = "default",
  padding = "medium",
  interactive = false,
  selected = false,
  className = "",
  ...props
}) {
  if (interactive) {
    const hasNestedInteractiveContent = (nodes) =>
      Children.toArray(nodes).some((node) => {
        if (!isValidElement(node)) return false;
        const elementType = node.type;
        const elementProps = node.props || {};
        if (
          elementType === "button" ||
          elementType === "a" ||
          elementType === "input" ||
          elementType === "select" ||
          elementType === "textarea" ||
          elementProps.role === "button" ||
          elementProps.role === "link"
        ) {
          return true;
        }
        return hasNestedInteractiveContent(elementProps.children);
      });

    if (hasNestedInteractiveContent(children)) {
      throw new Error(
        "Interactive Card cannot contain interactive elements. Render a static Card and place actions alongside it.",
      );
    }
  }

  const Component =
    interactive
      ? "button"
      : as && ["article", "section", "div"].includes(as)
        ? as
        : "article";
  const classes = [
    "yg-card",
    `yg-card--${variant}`,
    `yg-card--padding-${padding}`,
    interactive ? "yg-card--interactive" : "",
    selected ? "yg-card--selected" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  if (Component === "button") {
    return (
      <button type="button" {...props} className={classes}>
        {children}
      </button>
    );
  }

  return (
    <Component {...props} className={classes}>
      {children}
    </Component>
  );
}
