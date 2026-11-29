import AutofillButton from "./AutofillButton";
import { FieldError, RequiredMarker } from "./FieldMessages";

export default function CheckboxGroupField({ field, value, autofillValue, onChange, isMissing, disabled, index }) {
  const id = `autodoc-checkbox-group-${index}`;
  const selected = value && typeof value === "object" ? value : {};

  return (
    <fieldset className="autodoc-checkbox-group bux-form-element" disabled={disabled} aria-invalid={isMissing} aria-describedby={isMissing ? `${id}-error` : undefined}>
      <legend className="autodoc-field-label bux-descriptor">
        <span>{field.label}{field.required && <RequiredMarker className="bux-required" />}</span>
      </legend>
      {autofillValue !== undefined && <AutofillButton label={field.label} disabled={disabled} onAutofill={() => onChange(field.variable, autofillValue)} />}
      {isMissing && <FieldError id={`${id}-error`} className="bux-error" />}
      {field.choices.map((choice, choiceIndex) => (
        <label className="autodoc-checkbox-option" key={choice.label} htmlFor={`${id}-${choiceIndex}`}>
          <input
            id={`${id}-${choiceIndex}`}
            name={field.variable}
            type="checkbox"
            value={choice.label}
            checked={selected[choice.label] === true}
            onChange={(event) => onChange(field.variable, { ...selected, [choice.label]: event.target.checked })}
          />
          {choice.label}
        </label>
      ))}
    </fieldset>
  );
}
