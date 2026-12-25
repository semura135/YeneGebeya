import { fireEvent, render, screen } from "@testing-library/react";
jest.mock("./FormField.css", () => ({}));
import FormField from "./FormField.jsx";

describe("FormField", () => {
  test("associates a label and helper text", () => {
    render(<FormField label="Email" name="email" type="email" helperText="Use an AAU email" />);
    expect(screen.getByLabelText("Email")).toHaveAttribute("name", "email");
    expect(screen.getByText("Use an AAU email")).toBeVisible();
  });

  test("associates an error and announces it beside the field", () => {
    render(<FormField label="Title" name="title" required error="Title is required" />);
    const input = screen.getByLabelText(/Title/);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Title is required");
    expect(screen.getByRole("alert")).toHaveTextContent("Title is required");
  });

  test("supports input changes and native disabled state", () => {
    const handleChange = jest.fn();
    render(<FormField label="Name" name="name" onChange={handleChange} />);
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Selam" } });
    expect(handleChange).toHaveBeenCalled();
  });

  test("supports the native disabled state", () => {
    render(<FormField label="Locked name" name="lockedName" disabled />);
    expect(screen.getByLabelText("Locked name")).toBeDisabled();
  });

  test("renders textarea and select controls", () => {
    render(
      <>
        <FormField label="Description" name="description" type="textarea" />
        <FormField
          label="Category"
          name="category"
          type="select"
          placeholder="Choose category"
          options={[{ value: "books", label: "Books" }]}
        />
      </>,
    );
    expect(screen.getByLabelText("Description").tagName).toBe("TEXTAREA");
    expect(screen.getByLabelText("Category").tagName).toBe("SELECT");
  });

  test("supports checkbox and radio controls", () => {
    render(
      <>
        <FormField label="Accept terms" name="terms" type="checkbox" />
        <FormField
          label="Listing type"
          name="type"
          type="radio"
          value="sale"
          onChange={jest.fn()}
          options={[
            { value: "sale", label: "Sale" },
            { value: "giveaway", label: "Give away" },
          ]}
        />
      </>,
    );
    expect(screen.getByLabelText("Accept terms")).toHaveAttribute("type", "checkbox");
    expect(screen.getByLabelText("Sale")).toBeChecked();
  });

  test("generates unique IDs for fields with the same name", () => {
    render(
      <>
        <FormField label="Title one" name="title" />
        <FormField label="Title two" name="title" />
      </>,
    );
    const first = screen.getByLabelText("Title one");
    const second = screen.getByLabelText("Title two");
    expect(first.id).not.toBe("");
    expect(second.id).not.toBe("");
    expect(first.id).not.toBe(second.id);
  });

  test("supports radio defaultValue and controlled value", () => {
    const handleChange = jest.fn();
    const { rerender } = render(
      <FormField
        label="Type"
        name="type"
        type="radio"
        defaultValue="giveaway"
        onChange={handleChange}
        options={[
          { value: "sale", label: "Sale" },
          { value: "giveaway", label: "Give away" },
        ]}
      />,
    );
    expect(screen.getByLabelText("Give away")).toBeChecked();

    rerender(
      <FormField
        label="Type"
        name="type"
        type="radio"
        value="sale"
        onChange={handleChange}
        options={[
          { value: "sale", label: "Sale" },
          { value: "giveaway", label: "Give away" },
        ]}
      />,
    );
    expect(screen.getByLabelText("Sale")).toBeChecked();
    fireEvent.click(screen.getByLabelText("Give away"));
    expect(handleChange).toHaveBeenCalled();
  });

  test("associates helper and error text with the control", () => {
    render(
      <FormField
        id="description"
        label="Description"
        name="description"
        helperText="Maximum 500 characters"
        error="Description is required"
      />,
    );
    const control = screen.getByLabelText(/Description/);
    expect(control).toHaveAccessibleDescription(
      "Maximum 500 characters Description is required",
    );
  });
});
