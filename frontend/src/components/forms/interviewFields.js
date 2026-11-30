function prepareChoices(source, isCheckboxGroup) {
  const choices = [];

  if (Array.isArray(source.choices)) {
    for (const choice of source.choices) {
      if (!choice || typeof choice !== "object") {
        choices.push({ value: choice, label: choice, selected: false });
        continue;
      }
      if (isCheckboxGroup && !choice.variable_name) continue;

      let value = choice.value;
      if (value === undefined) value = choice.key;
      if (value === undefined) value = choice.id;
      if (value === undefined) value = choice.label;
      if (value === undefined) value = choice.name;

      let label = choice.label;
      if (label === undefined) label = choice.name;
      if (label === undefined) label = choice.text;
      if (label === undefined) label = value;

      choices.push({ value, label, selected: Boolean(choice.selected) });
    }
  } else if (source.choices && typeof source.choices === "object") {
    for (const value in source.choices) {
      choices.push({ value, label: source.choices[value], selected: false });
    }
  }

  if (source.inputtype === "yesnoradio" && choices.length === 0) {
    choices.push({ value: true, label: "Yes" }, { value: false, label: "No" });
  }
  return choices;
}

function getInitialValue(source, choices, isCheckboxGroup) {
  if (isCheckboxGroup) {
    return Object.fromEntries(choices.map((choice) => [choice.label, choice.selected]));
  }
  if (source.default !== undefined) return source.default;
  return choices.find((choice) => choice.selected)?.value;
}

function prepareField(source, index) {
  const variable = typeof source.variable_name === "string" && source.variable_name.trim() !== ""
    ? source.variable_name
    : null;
  const label = source.label || source.text || source.question || variable || "Unnamed field";
  const isNote = source.datatype === "note" || source.datatype === "html";
  const note = source.note || (isNote && source.label) || "";

  const kind = (source.field_type || source.datatype || source.type || source.input_type || "").toLowerCase();
  const isCheckboxGroup = kind === "checkboxes";
  const isBooleanChoice = source.inputtype === "yesnoradio";
  const choices = prepareChoices(source, isCheckboxGroup);

  return {
    index,
    variable,
    label,
    note,
    choices,
    initialValue: getInitialValue(source, choices, isCheckboxGroup),
    required: source.required !== false && !(isCheckboxGroup && source.none_of_the_above),
    isDate: kind === "date" || (typeof source.datatype === "string" && source.datatype.toLowerCase() === "date"),
    isCheckboxGroup,
    isBooleanChoice,
    isCheckbox: !isBooleanChoice && (
      kind.includes("yesno") || kind.includes("checkbox") || kind.includes("boolean") || kind === "yes/no"
    ),
    isMultiline: Boolean(source.multiline) || source.inputtype === "area" ||
      kind.includes("textarea") || kind.includes("multiline"),
  };
}

export function getQuestionFields(question) {
  const fields = Array.isArray(question?.fields) ? question.fields.map(prepareField) : [];
  return {
    question,
    fields,
    hasUnmappedFields: fields.some((field) => !field.note && !field.variable),
  };
}

export function applyInitialValues(fields, currentValues) {
  const values = { ...currentValues };
  for (const field of fields) {
    if (field.note || !field.variable) continue;
    if (values[field.variable] === undefined && field.initialValue !== undefined) {
      values[field.variable] = field.initialValue;
    }
  }
  return values;
}

export function questionVariables(fields, values) {
  const variables = {};
  for (const field of fields) {
    if (field.note || !field.variable) continue;

    let value = values[field.variable];
    if (value === undefined) {
      if (field.isCheckboxGroup) value = {};
      else if (field.isCheckbox) value = false;
      else value = "";
    }
    if (field.isBooleanChoice && value === "") value = null;
    variables[field.variable] = value;
  }
  return variables;
}
