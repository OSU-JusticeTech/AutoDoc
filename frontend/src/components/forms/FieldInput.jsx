import CheckboxField from "./CheckboxField";
import CheckboxGroupField from "./CheckboxGroupField";
import SelectionField from "./SelectionField";
import TextAreaField from "./TextAreaField";
import TextField from "./TextField";

import { getAutofillValue, fieldValuesMatch } from "./formValues";

export default function FieldInput({ field, index, value, onChange, showValidation, profileAnswers = {}, disabled = false }) {
  if (!field.variable) {
    return (
      <div className="bux-form-element">
        <p className="bux-descriptor">{field.label}</p>
        <p className="bux-error" role="alert">This field cannot be saved.</p>
      </div>
    );
  }

  let valueToShow = value;
  if (valueToShow === undefined) {
    valueToShow = field.initialValue;
  }
  if (valueToShow === undefined || valueToShow === null) {
    valueToShow = "";
  }

  const isRequired = field.required;
  let isMissing = false;
  if (showValidation && isRequired) {
    if (field.isCheckboxGroup) {
      isMissing = !Object.values(valueToShow).some((selected) => selected === true);
    } else if (field.isCheckbox) {
      isMissing = typeof valueToShow !== "boolean";
    } else {
      isMissing = valueToShow === "";
    }
  }

  const questionnaireValue = getAutofillValue(field, profileAnswers[field.variable]);
  const autofillValue = questionnaireValue !== undefined && !fieldValuesMatch(field, valueToShow, questionnaireValue)
    ? questionnaireValue
    : undefined;

  if (field.isCheckboxGroup) {
    return (
      <CheckboxGroupField
        field={field}
        value={valueToShow}
        autofillValue={autofillValue}
        onChange={onChange}
        isMissing={isMissing}
        disabled={disabled}
        index={index}
      />
    );
  }

  if (field.choices.length > 0) {
    return (
      <SelectionField
        variable={field.variable}
        label={field.label}
        choices={field.choices}
        valueToShow={valueToShow}
        autofillValue={autofillValue}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
        disabled={disabled}
      />
    );
  }

  if (field.isCheckbox) {
    return (
      <CheckboxField
        variable={field.variable}
        label={field.label}
        valueToShow={valueToShow}
        autofillValue={autofillValue}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
        disabled={disabled}
      />
    );
  }

  if (field.isMultiline) {
    return (
      <TextAreaField
        variable={field.variable}
        label={field.label}
        valueToShow={valueToShow}
        autofillValue={autofillValue}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
        disabled={disabled}
      />
    );
  }

  return (
    <TextField
      variable={field.variable}
      label={field.label}
      valueToShow={valueToShow}
      autofillValue={autofillValue}
      isRequired={isRequired}
      isMissing={isMissing}
      isDate={field.isDate}
      onChange={onChange}
      index={index}
      disabled={disabled}
    />
  );
}
