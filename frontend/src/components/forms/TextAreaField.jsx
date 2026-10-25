import AutofillButton from "./AutofillButton";
import { FieldError, RequiredMarker } from "./FieldMessages";

export default function TextAreaField({ variable, label, valueToShow, autofillValue, isRequired, isMissing, onChange, index, disabled }) {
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
          {isRequired && <RequiredMarker className="bux-required bux-text-area__required" />}
        </label>
        {autofillValue !== undefined && <AutofillButton disabled={disabled} label={label} onAutofill={() => onChange(variable, autofillValue)} />}
      </div>
      {isMissing && <FieldError className="bux-error bux-text-area__error-message" id={errorId} />}
      <textarea
        id={id}
        className={inputClass}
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
