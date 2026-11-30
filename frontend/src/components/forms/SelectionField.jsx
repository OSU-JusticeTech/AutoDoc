import { FieldError, RequiredMarker } from "./FieldMessages";

export default function SelectionField({ field, value, autofillButton, isMissing, onChange, index, disabled }) {
  const { variable, label, choices, required } = field;
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  const id = "autodoc-selection-" + safeVariable + "-" + index;
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-selection-dropdown__input bux-selection-dropdown__input--error"
    : "bux-selection-dropdown__input";

  const selectedIndex = choices.findIndex((choice) => JSON.stringify(choice.value) === JSON.stringify(value));
  const selectedValue = selectedIndex === -1 ? "" : "choice-" + selectedIndex;

  function handleChange(event) {
    const optionValue = event.target.value;

    if (optionValue === "") {
      onChange("");
      return;
    }

    const choiceIndex = Number(optionValue.slice("choice-".length));
    onChange(choices[choiceIndex].value);
  }

  return (
    <div className="bux-selection-dropdown bux-form-element">
      <div className="autodoc-field-label">
        <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={id}>
          {label}
          {required && <RequiredMarker className="bux-required bux-selection-dropdown__required" />}
        </label>
        {autofillButton}
      </div>
      {isMissing && <FieldError className="bux-error bux-selection-dropdown__error-message" id={errorId} />}
      <div className={inputClass}>
        <select
          id={id}
          name={variable}
          value={selectedValue}
          onChange={handleChange}
          required={required}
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
