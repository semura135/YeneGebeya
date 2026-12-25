import { useId } from "react";
import "./FormField.css";

export default function FormField({
  label,
  name,
  id,
  type = "text",
  value,
  defaultValue,
  onChange,
  onBlur,
  options = [],
  placeholder,
  helperText,
  error,
  required = false,
  disabled = false,
  className = "",
  ...props
}) {
  const generatedId = useId();
  const controlId = id || generatedId;
  const helperId = helperText ? `${controlId}-helper` : undefined;
  const errorId = error ? `${controlId}-error` : undefined;
  const describedBy = [helperId, errorId].filter(Boolean).join(" ") || undefined;
  const commonProps = {
    id: controlId,
    name,
    value,
    defaultValue,
    onChange,
    onBlur,
    required,
    disabled,
    "aria-invalid": error ? "true" : undefined,
    "aria-describedby": describedBy,
  };
  const fieldClassName = ["yg-form-field", error ? "yg-form-field--error" : "", className]
    .filter(Boolean)
    .join(" ");

  if (type === "checkbox") {
    return (
      <div className={fieldClassName}>
        <label className="yg-form-field__choice" htmlFor={controlId}>
          <input type="checkbox" {...commonProps} {...props} />
          <span>{label}</span>
        </label>
        {helperText ? (
          <p className="yg-form-field__helper" id={helperId}>
            {helperText}
          </p>
        ) : null}
        {error ? (
          <p className="yg-form-field__error" id={errorId} role="alert">
            {error}
          </p>
        ) : null}
      </div>
    );
  }

  if (type === "radio") {
    const isControlled = value !== undefined;
    return (
      <fieldset
        className={fieldClassName}
        disabled={disabled}
        aria-describedby={describedBy}
        aria-invalid={error ? "true" : undefined}
      >
        {label ? <legend className="yg-form-field__label">{label}</legend> : null}
        <div className="yg-form-field__radio-list">
          {options.map((option) => {
            const optionValue = typeof option === "string" ? option : option.value;
            const optionLabel = typeof option === "string" ? option : option.label;
            const optionDisabled = typeof option === "object" && option.disabled;
            const optionId = `${controlId}-${String(optionValue).replace(/\s+/g, "-").toLowerCase()}`;
            return (
              <label className="yg-form-field__radio" htmlFor={optionId} key={optionValue}>
                <input
                  {...props}
                  type="radio"
                  id={optionId}
                  name={name || controlId}
                  value={optionValue}
                  aria-describedby={describedBy}
                  aria-invalid={error ? "true" : undefined}
                  {...(isControlled
                    ? { checked: value === optionValue }
                    : { defaultChecked: defaultValue === optionValue })}
                  onChange={onChange}
                  onBlur={onBlur}
                  required={required}
                  disabled={disabled || optionDisabled}
                />
                <span>{optionLabel}</span>
              </label>
            );
          })}
        </div>
        {helperText ? (
          <p className="yg-form-field__helper" id={helperId}>
            {helperText}
          </p>
        ) : null}
        {error ? (
          <p className="yg-form-field__error" id={errorId} role="alert">
            {error}
          </p>
        ) : null}
      </fieldset>
    );
  }

  return (
    <div className={fieldClassName}>
      {label ? (
        <label className="yg-form-field__label" htmlFor={controlId}>
          {label}
          {required ? <span className="yg-form-field__required"> (required)</span> : null}
        </label>
      ) : null}
      {type === "textarea" ? (
        <textarea
          className="yg-form-field__control"
          {...commonProps}
          {...props}
          placeholder={placeholder}
        />
      ) : type === "select" ? (
        <select className="yg-form-field__control" {...commonProps} {...props}>
          {placeholder ? (
            <option value="" disabled>
              {placeholder}
            </option>
          ) : null}
          {options.map((option) => {
            const optionValue = typeof option === "string" ? option : option.value;
            const optionLabel = typeof option === "string" ? option : option.label;
            return (
              <option
                value={optionValue}
                key={optionValue}
                disabled={typeof option === "object" && option.disabled}
              >
                {optionLabel}
              </option>
            );
          })}
        </select>
      ) : (
        <input
          className="yg-form-field__control"
          type={type}
          {...commonProps}
          {...props}
          placeholder={placeholder}
        />
      )}
      {helperText ? (
        <p className="yg-form-field__helper" id={helperId}>
          {helperText}
        </p>
      ) : null}
      {error ? (
        <p className="yg-form-field__error" id={errorId} role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
