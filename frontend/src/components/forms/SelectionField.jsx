import { FieldError, RequiredMarker } from "./FieldMessages";

export default function SelectionField({ variable, label, choices, valueToShow, isRequired, isMissing, onChange, index }) {
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-selection-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-selection-dropdown__input bux-selection-dropdown__input--error"
    : "bux-selection-dropdown__input";

  return (
    <div className="bux-selection-dropdown bux-form-element">
      <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={id}>
        {label}
        {isRequired && <RequiredMarker className="bux-required bux-selection-dropdown__required" />}
      </label>
      {isMissing && <FieldError className="bux-error bux-selection-dropdown__error-message" id={errorId} />}
      <div className={inputClass}>
        <select
          id={id}
          name={variable}
          value={valueToShow}
          onChange={(event) => onChange(variable, event.target.value)}
          required={isRequired}
          aria-describedby={isMissing ? errorId : undefined}
          aria-invalid={isMissing}
        >
          <option value="">Select an option</option>
          {choices.map((choice) => (
            <option key={variable + "-" + choice.value} value={choice.value}>
              {choice.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
