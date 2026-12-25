import { fireEvent, render, screen } from "@testing-library/react";
jest.mock("./Modal.css", () => ({}));
import Modal from "./Modal.jsx";

beforeAll(() => {
  HTMLDialogElement.prototype.showModal =
    HTMLDialogElement.prototype.showModal ||
    function showModal() {
      this.setAttribute("open", "");
    };
  HTMLDialogElement.prototype.close =
    HTMLDialogElement.prototype.close ||
    function close() {
      this.removeAttribute("open");
      this.dispatchEvent(new Event("close"));
    };
});

describe("Modal", () => {
  test("renders a closed dialog and a clearly named open dialog", () => {
    const { rerender } = render(
      <Modal open={false} title="Remove listing" onClose={jest.fn()}>
        Confirmation text
      </Modal>,
    );
    expect(screen.getByRole("dialog", { hidden: true })).not.toHaveAttribute("open");

    rerender(
      <Modal open title="Remove listing" onClose={jest.fn()}>
        Confirmation text
      </Modal>,
    );
    expect(screen.getByRole("dialog", { name: "Remove listing" })).toBeVisible();
  });

  test("calls onClose once for Escape and ignores a later backdrop dismissal", () => {
    const handleClose = jest.fn();
    render(
      <Modal open title="Confirm" description="Choose carefully" onClose={handleClose}>
        <button type="button">Cancel</button>
      </Modal>,
    );
    const dialog = screen.getByRole("dialog", { name: "Confirm" });
    fireEvent(dialog, new Event("cancel", { bubbles: true, cancelable: true }));
    expect(handleClose).toHaveBeenCalled();

    fireEvent.mouseDown(dialog);
    expect(handleClose).toHaveBeenCalledTimes(1);
  });

  test("can disable Escape and backdrop dismissal", () => {
    const handleClose = jest.fn();
    render(
      <Modal open title="Confirm" onClose={handleClose} closeOnEscape={false} closeOnBackdrop={false}>
        Content
      </Modal>,
    );
    const dialog = screen.getByRole("dialog", { name: "Confirm" });
    fireEvent(dialog, new Event("cancel", { bubbles: true, cancelable: true }));
    fireEvent.mouseDown(dialog);
    expect(handleClose).not.toHaveBeenCalled();
  });

  test("moves focus into the dialog and restores the triggering element", () => {
    const trigger = document.createElement("button");
    trigger.textContent = "Open";
    document.body.appendChild(trigger);
    trigger.focus();

    const { rerender } = render(
      <Modal open={false} title="Confirm" onClose={jest.fn()}>
        <button type="button">Cancel</button>
      </Modal>,
    );
    rerender(
      <Modal open title="Confirm" onClose={jest.fn()}>
        <button type="button">Cancel</button>
      </Modal>,
    );

    expect(screen.getByRole("button", { name: "Cancel" })).toHaveFocus();

    rerender(
      <Modal open={false} title="Confirm" onClose={jest.fn()}>
        <button type="button">Cancel</button>
      </Modal>,
    );
    expect(trigger).toHaveFocus();
    trigger.remove();
  });

  test("Escape closes exactly once", () => {
    const handleClose = jest.fn();
    render(
      <Modal open title="Confirm" onClose={handleClose}>
        <button type="button">Cancel</button>
      </Modal>,
    );
    const dialog = screen.getByRole("dialog", { name: "Confirm" });

    fireEvent(dialog, new Event("cancel", { bubbles: true, cancelable: true }));
    fireEvent(dialog, new Event("close"));
    expect(handleClose).toHaveBeenCalledTimes(1);
  });
});
