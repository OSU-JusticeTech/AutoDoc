import CheckboxField from "./CheckboxField";
import SelectionField from "./SelectionField";
import TextAreaField from "./TextAreaField";
import TextField from "./TextField";

export default function FieldInput({ field, index, value, onChange, showValidation }) {
  let valueToShow = value;
  if (valueToShow === undefined || valueToShow === null) {
    valueToShow = field.initialValue;
  }
  if (valueToShow === undefined || valueToShow === null) {
    valueToShow = "";
  }

  const isRequired = field.required;
  let isMissing = false;
  if (showValidation && isRequired) {
    if (field.isCheckbox) {
      isMissing = !valueToShow;
    } else {
      isMissing = valueToShow === "";
    }
  }

  if (field.choices.length > 0) {
    return (
      <SelectionField
        variable={field.variable}
        label={field.label}
        choices={field.choices}
        valueToShow={valueToShow}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
      />
    );
  }

  if (field.isCheckbox) {
    return (
      <CheckboxField
        variable={field.variable}
        label={field.label}
        valueToShow={valueToShow}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
      />
    );
  }

  if (field.isMultiline) {
    return (
      <TextAreaField
        variable={field.variable}
        label={field.label}
        valueToShow={valueToShow}
        isRequired={isRequired}
        isMissing={isMissing}
        onChange={onChange}
        index={index}
      />
    );
  }

  return (
    <TextField
      variable={field.variable}
      label={field.label}
      valueToShow={valueToShow}
      isRequired={isRequired}
      isMissing={isMissing}
      onChange={onChange}
      index={index}
    />
  );
}
