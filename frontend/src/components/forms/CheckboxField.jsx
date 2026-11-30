import { FieldError, RequiredMarker } from "./FieldMessages";

export default function CheckboxField({ field, value, autofillButton, isMissing, onChange, index, disabled }) {
  const { variable, label, required } = field;
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-checkbox-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const fieldsetClass = isMissing
    ? "bux-checkbox__fieldset bux-checkbox__fieldset--error"
    : "bux-checkbox__fieldset";

  return (
    <div className="bux-checkbox bux-form-element">
      <fieldset
        id={id}
        className={fieldsetClass}
        name={variable}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
      >
        <legend className="bux-legend bux-checkbox__legend autodoc-field-label">
          <span>{label}</span>
          {required && <RequiredMarker className="bux-required bux-checkbox__required" />}
        </legend>
        {autofillButton}
        {isMissing && <FieldError className="bux-error bux-checkbox__error-message" id={errorId} />}
        <div className="autodoc-yes-no-options">
          {[true, false].map((answer) => (
            <label className="autodoc-radio-option" key={String(answer)}>
              <input
                type="radio"
                name={variable}
                checked={Boolean(value) === answer}
                required={required}
                onChange={() => onChange(answer)}
                disabled={disabled}
              />
              {answer ? "Yes" : "No"}
            </label>
          ))}
        </div>
      </fieldset>
    </div>
  );
}
