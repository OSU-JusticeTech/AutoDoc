import CheckboxField from "./CheckboxField";
import SelectionField from "./SelectionField";
import TextAreaField from "./TextAreaField";
import TextField from "./TextField";

function getAutofillValue(field, answer) {
  if (answer === null || answer === undefined || answer.trim() === "") {
    return undefined;
  }

  if (field.isCheckbox) {
    if (answer === "true") return true;
    if (answer === "false") return false;
    return undefined;
  }

  if (field.choices.length > 0) {
    const choice = field.choices.find((item) => String(item.value) === answer);
    return choice ? choice.value : undefined;
  }

  if (field.isDate) {
    return /^\d{4}-\d{2}-\d{2}$/.test(answer) ? answer : undefined;
  }

  return answer;
}

export default function FieldInput({ field, index, value, onChange, showValidation, profileAnswers = {} }) {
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
    if (field.isCheckbox) {
      isMissing = !valueToShow;
    } else {
      isMissing = valueToShow === "";
    }
  }

  const autofillValue = getAutofillValue(field, profileAnswers[field.variable]);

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
    />
  );
}
