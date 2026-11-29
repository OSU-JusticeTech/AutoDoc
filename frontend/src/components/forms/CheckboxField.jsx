import AutofillButton from "./AutofillButton";
import { FieldError, RequiredMarker } from "./FieldMessages";

export default function CheckboxField({ variable, label, valueToShow, autofillValue, isRequired, isMissing, onChange, index, disabled }) {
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
          {isRequired && <RequiredMarker className="bux-required bux-checkbox__required" />}
        </legend>
        {autofillValue !== undefined && <AutofillButton disabled={disabled} label={label} onAutofill={() => onChange(variable, autofillValue)} />}
        {isMissing && <FieldError className="bux-error bux-checkbox__error-message" id={errorId} />}
        <div className="autodoc-yes-no-options">
          {[true, false].map((answer) => (
            <label className="autodoc-radio-option" key={String(answer)}>
              <input
                type="radio"
                name={variable}
                checked={Boolean(valueToShow) === answer}
                required={isRequired}
                onChange={() => onChange(variable, answer)}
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
