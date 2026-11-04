import AutofillButton from "./AutofillButton";
import { FieldError, RequiredMarker } from "./FieldMessages";

export default function SelectionField({ variable, label, choices, valueToShow, autofillValue, isRequired, isMissing, onChange, index, disabled }) {
  function handleChange(event) {
    const optionValue = event.target.value;

    if (optionValue === "") {
      onChange(variable, "");
      return;
    }

    const choiceIndex = Number(optionValue.slice("choice-".length));
    onChange(variable, choices[choiceIndex].value);
  }
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-selection-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-selection-dropdown__input bux-selection-dropdown__input--error"
    : "bux-selection-dropdown__input";
  const selectedIndex = choices.findIndex((choice) => JSON.stringify(choice.value) === JSON.stringify(valueToShow));
  const selectedValue = selectedIndex === -1 ? "" : "choice-" + selectedIndex;

  return (
    <div className="bux-selection-dropdown bux-form-element">
      <div className="autodoc-field-label">
        <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={id}>
          {label}
          {isRequired && <RequiredMarker className="bux-required bux-selection-dropdown__required" />}
        </label>
        {autofillValue !== undefined && <AutofillButton disabled={disabled} label={label} onAutofill={() => onChange(variable, autofillValue)} />}
      </div>
      {isMissing && <FieldError className="bux-error bux-selection-dropdown__error-message" id={errorId} />}
      <div className={inputClass}>
        <select
          id={id}
          name={variable}
          value={selectedValue}
          onChange={handleChange}
          required={isRequired}
          aria-describedby={isMissing ? errorId : undefined}
          aria-invalid={isMissing}
          disabled={disabled}
        >
          <option value="">Select an option</option>
          {choices.map((choice, choiceIndex) => (
            <option key={variable + "-" + choiceIndex} value={"choice-" + choiceIndex}>
              {choice.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
