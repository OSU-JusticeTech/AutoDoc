export function getAutofillValue(field, answer) {
  if (answer === null || answer === undefined || (typeof answer === "string" && answer.trim() === "")) return undefined;

  if (field.isCheckboxGroup) {
    let selected;
    try {
      selected = typeof answer === "string" ? JSON.parse(answer) : answer;
    } catch {
      return undefined;
    }
    if (!Array.isArray(selected) || selected.some((item) => !field.choices.some((choice) => choice.label === item))) return undefined;
    return Object.fromEntries(field.choices.map((choice) => [choice.label, selected.includes(choice.label)]));
  }

  if (field.isCheckbox) {
    if (answer === true || answer === "true") return true;
    if (answer === false || answer === "false") return false;
    return undefined;
  }

  if (field.choices.length > 0) {
    const choice = field.choices.find((item) => String(item.value) === String(answer));
    return choice ? choice.value : undefined;
  }

  if (field.isDate) return typeof answer === "string" && /^\d{4}-\d{2}-\d{2}$/.test(answer) ? answer : undefined;
  return answer;
}

export function effectiveFieldValue(field, value) {
  if (value === undefined) value = field.initialValue;
  if (value === undefined || value === null) return field.isCheckboxGroup ? {} : field.isCheckbox ? false : "";
  return value;
}

export function fieldValuesMatch(field, first, second) {
  first = effectiveFieldValue(field, first);
  second = effectiveFieldValue(field, second);
  if (field.isCheckboxGroup) return field.choices.every((choice) => Boolean(first[choice.label]) === Boolean(second[choice.label]));
  if (field.isCheckbox) return Boolean(first) === Boolean(second);
  return String(first) === String(second);
}

export function displayFieldValue(field, value) {
  value = effectiveFieldValue(field, value);
  if (field.isCheckboxGroup) return field.choices.filter((choice) => value[choice.label]).map((choice) => choice.label).join(", ") || "None selected";
  if (field.isCheckbox) return value ? "Yes" : "No";
  if (value === "") return "Not answered";
  const choice = field.choices.find((item) => String(item.value) === String(value));
  return String(choice ? choice.label : value);
}
