import { FieldError, RequiredMarker } from "./FieldMessages";

export default function TextField({ field, value, autofillButton, isMissing, onChange, index, disabled }) {
  const { variable, label, required, isDate } = field;
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-text-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-form-element__control bux-text-field__input bux-text-field__input--error"
    : "bux-form-element__control bux-text-field__input";

  return (
    <div className="bux-text-field bux-form-element">
      <div className="autodoc-field-label">
        <label className="bux-descriptor bux-text-field__label" htmlFor={id}>
          {label}
          {required && <RequiredMarker className="bux-required bux-text-field__required" />}
        </label>
        {autofillButton}
      </div>
      {isMissing && <FieldError className="bux-error bux-text-field__error-message" id={errorId} />}
      <input
        id={id}
        className={inputClass}
        type={isDate ? "date" : "text"}
        name={variable}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        required={required}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
        disabled={disabled}
      />
    </div>
  );
}
