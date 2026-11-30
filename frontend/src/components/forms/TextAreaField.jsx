import { FieldError, RequiredMarker } from "./FieldMessages";

export default function TextAreaField({ field, value, autofillButton, isMissing, onChange, index, disabled }) {
  const { variable, label, required } = field;
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-textarea-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-form-element__control bux-text-area__text-area bux-text-area__text-area--error"
    : "bux-form-element__control bux-text-area__text-area";

  return (
    <div className="bux-text-area bux-form-element">
      <div className="autodoc-field-label">
        <label className="bux-descriptor bux-text-area__label" htmlFor={id}>
          {label}
          {required && <RequiredMarker className="bux-required bux-text-area__required" />}
        </label>
        {autofillButton}
      </div>
      {isMissing && <FieldError className="bux-error bux-text-area__error-message" id={errorId} />}
      <textarea
        id={id}
        className={inputClass}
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
