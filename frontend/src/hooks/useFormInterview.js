import { useEffect, useRef, useState } from "react";
import api from "../api";

function createInitialState() {
  return {
    question: null,
    fields: [],
    values: {},
    savedValues: {},
    submitting: false,
    saving: false,
    error: "",
    saveError: "",
    saveMessage: "",
    hasUnmappedFields: false,
  };
}

function valuesMatch(first, second) {
  return JSON.stringify(first) === JSON.stringify(second);
}

function prepareFields(question) {
  if (!question || !Array.isArray(question.fields)) return [];

  const fields = [];
  for (let index = 0; index < question.fields.length; index += 1) {
    const source = question.fields[index];

    let note = "";
    if (source.note) note = source.note;
    else if (source.datatype === "note" && source.label) note = source.label;
    else if (source.datatype === "html" && source.label) note = source.label;

    const variable = typeof source.variable_name === "string" && source.variable_name.trim() !== ""
      ? source.variable_name
      : null;

    let label = source.label;
    if (!label) label = source.text;
    if (!label) label = source.question;
    if (!label) label = variable || "Unnamed field";

    let kind = source.field_type;
    if (!kind) kind = source.datatype;
    if (!kind) kind = source.type;
    if (!kind) kind = source.input_type;
    if (kind) kind = kind.toLowerCase();
    else kind = "";

    const choices = [];
    if (Array.isArray(source.choices)) {
      for (const choice of source.choices) {
        if (choice && typeof choice === "object") {
          let value = choice.value;
          if (value === undefined) value = choice.key;
          if (value === undefined) value = choice.id;
          if (value === undefined) value = choice.label;
          if (value === undefined) value = choice.name;

          let choiceLabel = choice.label;
          if (choiceLabel === undefined) choiceLabel = choice.name;
          if (choiceLabel === undefined) choiceLabel = choice.text;
          if (choiceLabel === undefined) choiceLabel = value;

          choices.push({ value, label: choiceLabel, selected: Boolean(choice.selected) });
        } else {
          choices.push({ value: choice, label: choice, selected: false });
        }
      }
    } else if (source.choices && typeof source.choices === "object") {
      for (const value in source.choices) {
        choices.push({ value, label: source.choices[value], selected: false });
      }
    }

    let initialValue;
    if (source.default !== undefined) {
      initialValue = source.default;
    } else {
      for (const choice of choices) {
        if (choice.selected) {
          initialValue = choice.value;
          break;
        }
      }
    }

    fields.push({
      index,
      variable,
      label,
      initialValue,
      choices,
      required: source.required !== false,
      isDate:
        kind === "date" ||
        (typeof source.datatype === "string" && source.datatype.toLowerCase() === "date"),
      isCheckbox:
        kind.indexOf("yesno") !== -1 ||
        kind.indexOf("checkbox") !== -1 ||
        kind.indexOf("boolean") !== -1 ||
        kind === "yes/no",
      isMultiline:
        Boolean(source.multiline) ||
        source.inputtype === "area" ||
        kind.indexOf("textarea") !== -1 ||
        kind.indexOf("multiline") !== -1,
      note,
    });
  }

  return fields;
}

function applyInitialValues(fields, currentValues) {
  const values = { ...currentValues };
  for (const field of fields) {
    if (field.note || !field.variable) {
      continue;
    }
    if (values[field.variable] === undefined && field.initialValue !== undefined) {
      values[field.variable] = field.initialValue;
    }
  }
  return values;
}

function questionVariables(fields, values) {
  const variables = {};
  for (const field of fields) {
    if (field.note || !field.variable) {
      continue;
    }
    let value = values[field.variable];
    if (value === undefined) {
      value = field.isCheckbox ? false : "";
    }
    variables[field.variable] = value;
  }
  return variables;
}

function getErrorMessage(error) {
  let message = "Something went wrong.";
  if (error && error.message) {
    message = error.message;
  }

  if (error && error.response && error.response.data) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") {
      message = detail;
    } else if (detail) {
      message = JSON.stringify(detail);
    }
  }

  return message;
}

function getValidationMessage(question) {
  if (!question || !question.errors) {
    return "";
  }

  if (typeof question.errors === "string") {
    return question.errors;
  }

  if (Array.isArray(question.errors)) {
    return question.errors.filter((message) => typeof message === "string").join(" ");
  }

  return "Some fields need attention and contain errors.";
}

export default function useFormInterview(formId, projectId) {
  const [state, setState] = useState(createInitialState);
  const mountedRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    mountedRef.current = true;

    async function loadQuestion() {
      try {
        const response = await api.post(`/api/projects/${projectId}/forms/${formId}/interview`);
        if (cancelled) return;

        const question = response.data.question;
        const fields = prepareFields(question);
        const returnedValues = response.data.values && typeof response.data.values === "object"
          ? response.data.values
          : {};
        const values = applyInitialValues(fields, returnedValues);
        setState({
          ...createInitialState(),
          question,
          fields,
          values,
          savedValues: { ...values },
          hasUnmappedFields: fields.some((field) => !field.note && !field.variable),
        });
      } catch (error) {
        if (cancelled) return;

        setState((current) => ({
          ...current,
          submitting: false,
          error: getErrorMessage(error),
        }));
      }
    }

    loadQuestion();

    return () => {
      cancelled = true;
      mountedRef.current = false;
    };
  }, [formId, projectId]);

  const hasUnsavedChanges = !valuesMatch(
    questionVariables(state.fields, state.values),
    questionVariables(state.fields, state.savedValues),
  );
  useEffect(() => {
    if (!hasUnsavedChanges) {
      return undefined;
    }

    function warnBeforeUnload(event) {
      event.preventDefault();
      event.returnValue = "";
    }

    window.addEventListener("beforeunload", warnBeforeUnload);
    return () => window.removeEventListener("beforeunload", warnBeforeUnload);
  }, [hasUnsavedChanges]);

  function updateValue(variable, value) {
    if (!variable) {
      return;
    }

    setState((current) => ({
      ...current,
      values: { ...current.values, [variable]: value },
      saveError: "",
      saveMessage: "",
    }));
  }

  async function saveProgress() {
    if (state.saving || state.submitting) {
      return;
    }

    if (state.hasUnmappedFields) {
      setState((current) => ({
        ...current,
        saveError: "This question's progress cannot be saved.",
        saveMessage: "",
      }));
      return;
    }

    const variables = questionVariables(state.fields, state.values);
    setState((current) => ({
      ...current,
      saving: true,
      saveError: "",
      saveMessage: "",
    }));

    try {
      await api.put(`/api/projects/${projectId}/forms/${formId}/interview`, { variables });
      if (!mountedRef.current) return;

      setState((current) => ({
        ...current,
        savedValues: { ...current.savedValues, ...variables },
        saving: false,
        saveError: "",
        saveMessage: "Your progress has been saved.",
      }));
    } catch (error) {
      if (!mountedRef.current) return;

      setState((current) => ({
        ...current,
        saving: false,
        saveError: `${getErrorMessage(error)} Your unsaved answers are still available.`,
        saveMessage: "",
      }));
    }
  }

  async function submitAnswer(event) {
    event.preventDefault();
    if (state.submitting || state.saving) {
      return;
    }

    const variables = questionVariables(state.fields, state.values);
    const submittedValues = { ...state.values, ...variables };
    const questionName = state.question && state.question.questionName;
    const eventList = state.question && state.question.event_list;
    setState((current) => ({
      ...current,
      values: { ...current.values, ...variables },
      submitting: true,
      error: "",
    }));

    try {
      const response = await api.post(`/api/projects/${projectId}/forms/${formId}/interview/answer`, {
        variables,
        questionName,
        eventList,
      });
      if (!mountedRef.current) return;

      const question = response.data.question;
      const fields = prepareFields(question);
      const validationMessage = getValidationMessage(question);
      setState((current) => {
        const returnedValues = response.data.values && typeof response.data.values === "object"
          ? response.data.values
          : {};
        const currentValues = { ...current.values };
        const savedValues = { ...current.savedValues, ...variables };
        for (const variable in returnedValues) {
          if (currentValues[variable] === submittedValues[variable]) {
            currentValues[variable] = returnedValues[variable];
            savedValues[variable] = returnedValues[variable];
          }
        }
        const values = applyInitialValues(fields, currentValues);
        const nextQuestionValues = questionVariables(fields, values);
        for (const variable in nextQuestionValues) {
          if (
            !Object.prototype.hasOwnProperty.call(variables, variable) &&
            !Object.prototype.hasOwnProperty.call(savedValues, variable)
          ) {
            savedValues[variable] = nextQuestionValues[variable];
          }
        }

        return {
          ...current,
          question,
          fields,
          values,
          savedValues,
          submitting: false,
          error: validationMessage,
          saveError: "",
          saveMessage: "",
          hasUnmappedFields: fields.some((field) => !field.note && !field.variable),
        };
      });
    } catch (error) {
      if (!mountedRef.current) return;

      setState((current) => ({
        ...current,
        submitting: false,
        error: getErrorMessage(error),
      }));
    }
  }

  return {
    state,
    updateValue,
    submitAnswer,
    saveProgress,
    hasUnsavedChanges,
    showValidation: Boolean(state.error && state.question && state.question.errors),
  };
}
