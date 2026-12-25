import { useEffect, useId, useRef } from "react";
import "./Modal.css";

export default function Modal({
  open = false,
  onClose,
  title,
  description,
  children,
  footer,
  closeOnBackdrop = true,
  closeOnEscape = true,
  className = "",
}) {
  const dialogRef = useRef(null);
  const triggerRef = useRef(null);
  const onCloseRef = useRef(onClose);
  const closeHandledRef = useRef(false);
  const closingRef = useRef(false);
  const suppressCloseEventRef = useRef(false);
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;

    if (open) {
      if (!dialog.open) {
        triggerRef.current = document.activeElement;
        closeHandledRef.current = false;
        closingRef.current = false;
        suppressCloseEventRef.current = false;

        if (typeof dialog.showModal !== "function") {
          dialog.setAttribute("open", "");
          dialog.setAttribute("role", "dialog");
          dialog.setAttribute("aria-modal", "true");
          dialog.setAttribute("tabindex", "-1");
          const inertElements = [];
          const siblings = Array.from(dialog.parentElement?.children || []).filter(
            (element) => element !== dialog,
          );
          siblings.forEach((element) => {
            if (!element.inert) {
              element.inert = true;
              inertElements.push(element);
            }
          });

          function handleFallbackKeyDown(event) {
            if (event.key === "Escape" && closeOnEscape) {
              event.preventDefault();
              if (closingRef.current || closeHandledRef.current) return;
              closingRef.current = true;
              closeHandledRef.current = true;
              dialog.removeAttribute("open");
              if (onCloseRef.current) onCloseRef.current();
              if (triggerRef.current?.focus) triggerRef.current.focus();
              return;
            }
            if (event.key !== "Tab") return;

            const focusable = Array.from(
              dialog.querySelectorAll(
                "button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [href], [tabindex]:not([tabindex='-1'])",
              ),
            ).filter((element) => !element.hidden);
            if (focusable.length === 0) {
              event.preventDefault();
              dialog.focus();
              return;
            }
            const first = focusable[0];
            const last = focusable[focusable.length - 1];
            if (event.shiftKey && document.activeElement === first) {
              event.preventDefault();
              last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault();
              first.focus();
            }
          }

          document.addEventListener("keydown", handleFallbackKeyDown);
          const firstFocusable = dialog.querySelector(
            "button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [href], [tabindex]:not([tabindex='-1'])",
          );
          if (firstFocusable) firstFocusable.focus();
          else dialog.focus();

          return () => {
            document.removeEventListener("keydown", handleFallbackKeyDown);
            inertElements.forEach((element) => {
              element.inert = false;
            });
          };
        }

        dialog.showModal();
      }

      const firstFocusable = dialog.querySelector(
        "button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [href], [tabindex]:not([tabindex='-1'])",
      );
      if (firstFocusable) firstFocusable.focus();
      return undefined;
    }

    if (dialog.open) {
      suppressCloseEventRef.current = true;
      closingRef.current = false;
      if (typeof dialog.close === "function") dialog.close();
      else dialog.removeAttribute("open");
    }
    if (triggerRef.current?.focus) triggerRef.current.focus();
    return undefined;
  }, [open, closeOnEscape]);

  function handleNativeClose() {
    if (suppressCloseEventRef.current) {
      suppressCloseEventRef.current = false;
      closingRef.current = false;
      if (triggerRef.current?.focus) triggerRef.current.focus();
      return;
    }
    if (closeHandledRef.current) return;
    closeHandledRef.current = true;
    closingRef.current = false;
    if (onCloseRef.current) onCloseRef.current();
    if (triggerRef.current?.focus) triggerRef.current.focus();
  }

  function requestClose() {
    if (!open || closingRef.current || closeHandledRef.current) return;
    closingRef.current = true;
    const dialog = dialogRef.current;
    if (dialog?.open) {
      if (typeof dialog.close === "function") {
        dialog.close();
      } else {
        dialog.removeAttribute("open");
        handleNativeClose();
      }
    }
  }

  function handleCancel(event) {
    if (!closeOnEscape) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    requestClose();
  }

  function handleBackdropMouseDown(event) {
    if (closeOnBackdrop && event.target === event.currentTarget) requestClose();
  }

  return (
    <dialog
      ref={dialogRef}
      className={["yg-modal", className].filter(Boolean).join(" ")}
      aria-labelledby={title ? titleId : undefined}
      aria-describedby={description ? descriptionId : undefined}
      onCancel={handleCancel}
      onMouseDown={handleBackdropMouseDown}
      onClose={handleNativeClose}
    >
      <div className="yg-modal__panel">
        {title ? (
          <h2 className="yg-modal__title" id={titleId}>
            {title}
          </h2>
        ) : null}
        {description ? (
          <p className="yg-modal__description" id={descriptionId}>
            {description}
          </p>
        ) : null}
        {children ? <div className="yg-modal__body">{children}</div> : null}
        {footer ? <div className="yg-modal__footer">{footer}</div> : null}
      </div>
    </dialog>
  );
}
