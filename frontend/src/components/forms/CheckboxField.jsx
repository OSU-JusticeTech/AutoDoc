import { FieldError, RequiredMarker } from "./FieldMessages";

export default function CheckboxField({ variable, label, valueToShow, isRequired, isMissing, onChange, index }) {
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-checkbox-" + safeVariable + "-" + index;
  const optionId = id + "-option";
  const errorId = id + "-error";
  const fieldsetClass = isMissing
    ? "bux-checkbox__fieldset bux-checkbox__fieldset--error"
    : "bux-checkbox__fieldset";
  const optionClass = isMissing
    ? "bux-checkbox__option bux-checkbox__option--error"
    : "bux-checkbox__option";

  return (
    <div className="bux-checkbox bux-form-element">
      <fieldset
        id={id}
        className={fieldsetClass}
        name={variable}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
      >
        <legend className="bux-legend bux-checkbox__legend">
          {label}
          {isRequired && <RequiredMarker className="bux-required bux-checkbox__required" />}
        </legend>
        {isMissing && <FieldError className="bux-error bux-checkbox__error-message" id={errorId} />}
        <div className="bux-checkbox__input-spacer">
          <div className={optionClass}>
            <input
              id={optionId}
              type="checkbox"
              name={variable}
              checked={Boolean(valueToShow)}
              onChange={(event) => onChange(variable, event.target.checked)}
              required={isRequired}
            />
            <div className="bux-checkbox__option__content">
              <label htmlFor={optionId}>Yes</label>
            </div>
          </div>
        </div>
      </fieldset>
    </div>
  );
}
