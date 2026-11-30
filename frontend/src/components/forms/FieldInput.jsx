import AutofillButton from "./AutofillButton";
import CheckboxField from "./CheckboxField";
import CheckboxGroupField from "./CheckboxGroupField";
import SelectionField from "./SelectionField";
import TextAreaField from "./TextAreaField";
import TextField from "./TextField";
import { getAutofillValue, fieldValuesMatch } from "./formValues";

function isMissingValue(field, value) {
  if (field.isCheckboxGroup) {
    return !Object.values(value).some((selected) => selected === true);
  }
  if (field.isCheckbox) return typeof value !== "boolean";
  return value === "";
}

export default function FieldInput({
  field,
  index,
  value,
  onChange,
  showValidation,
  profileAnswers = {},
  disabled = false,
}) {
  if (!field.variable) {
    return (
      <div className="bux-form-element">
        <p className="bux-descriptor">{field.label}</p>
        <p className="bux-error" role="alert">This field cannot be saved.</p>
      </div>
    );
  }

  const initialOrEnteredValue = value === undefined ? field.initialValue : value;
  const displayedValue = initialOrEnteredValue ?? "";
  const isMissing = Boolean(showValidation && field.required && isMissingValue(field, displayedValue));
  const questionnaireValue = getAutofillValue(field, profileAnswers[field.variable]);
  const canAutofill = questionnaireValue !== undefined &&
    !fieldValuesMatch(field, displayedValue, questionnaireValue);

  function changeValue(nextValue) {
    onChange(field.variable, nextValue);
  }

  const autofillButton = canAutofill && (
    <AutofillButton
      label={field.label}
      disabled={disabled}
      onAutofill={() => changeValue(questionnaireValue)}
    />
  );

  const inputProps = {
    field,
    index,
    value: displayedValue,
    onChange: changeValue,
    isMissing,
    disabled,
    autofillButton,
  };

  if (field.isCheckboxGroup) return <CheckboxGroupField {...inputProps} />;
  if (field.choices.length > 0) return <SelectionField {...inputProps} />;
  if (field.isCheckbox) return <CheckboxField {...inputProps} />;
  if (field.isMultiline) return <TextAreaField {...inputProps} />;
  return <TextField {...inputProps} />;
}
