import AutofillButton from "./AutofillButton";
import { FieldError, RequiredMarker } from "./FieldMessages";

export default function TextField({ variable, label, valueToShow, autofillValue, isRequired, isMissing, isDate, onChange, index, disabled }) {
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
          {isRequired && <RequiredMarker className="bux-required bux-text-field__required" />}
        </label>
        {autofillValue !== undefined && <AutofillButton disabled={disabled} label={label} onAutofill={() => onChange(variable, autofillValue)} />}
      </div>
      {isMissing && <FieldError className="bux-error bux-text-field__error-message" id={errorId} />}
      <input
        id={id}
        className={inputClass}
        type={isDate ? "date" : "text"}
        name={variable}
        value={valueToShow}
        onChange={(event) => onChange(variable, event.target.value)}
        required={isRequired}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
        disabled={disabled}
      />
    </div>
  );
}
