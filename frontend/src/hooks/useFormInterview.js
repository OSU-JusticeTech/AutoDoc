import { useEffect, useRef, useState } from "react";
import api from "../api";

const ATTENTION_ERROR = "Some fields need attention and contain errors.";

function createInitialState() {
  return {
    session: "",
    secret: null,
    question: null,
    fields: [],
    values: {},
    submitting: false,
    error: "",
  };
}

function prepareFields(question) {
  if (!question || !Array.isArray(question.fields)) return [];

  const fields = [];
  for (let index = 0; index < question.fields.length; index += 1) {
    const source = question.fields[index];
    let variable = source.variable_name;
    if (!variable) variable = source.variable;
    if (!variable) variable = source.name;
    if (!variable) variable = source.field;
    if (!variable) variable = source.id;
    if (!variable) variable = "field_" + (index + 1);

    let label = source.label;
    if (!label) label = source.text;
    if (!label) label = source.question;
    if (!label) label = variable;

    let kind = source.field_type;
    if (!kind) kind = source.datatype;
    if (!kind) kind = source.type;
    if (!kind) kind = source.input_type;
    if (kind) kind = kind.toLowerCase();
    else kind = "";

    let note = "";
    if (source.note) note = source.note;
    else if (source.datatype === "note" && source.label) note = source.label;
    else if (source.datatype === "html" && source.label) note = source.label;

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
    if (source.default !== undefined && source.default !== null) {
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
      choices,
      initialValue,
      required: source.required !== false,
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

function getInitialValues(fields) {
  const values = {};
  for (const field of fields) {
    if (!field.note && field.initialValue !== undefined) {
      values[field.variable] = field.initialValue;
    }
  }
  return values;
}

function getSubmissionValues(fields, values) {
  const submitted = {};
  for (const field of fields) {
    if (field.note) continue;

    if (values[field.variable] !== undefined) {
      submitted[field.variable] = values[field.variable];
    } else if (field.isCheckbox) {
      submitted[field.variable] = false;
    } else {
      submitted[field.variable] = "";
    }
  }
  return submitted;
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

export default function useFormInterview(formId) {
  const [state, setState] = useState(createInitialState);
  const mountedRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    mountedRef.current = true;

    async function loadQuestion() {
      try {
        const response = await api.get("/api/forms/" + formId + "/question");
        if (cancelled) return;

        const question = response.data.question;
        const fields = prepareFields(question);
        setState({
          session: response.data.session,
          secret: response.data.secret || null,
          question,
          fields,
          values: getInitialValues(fields),
          submitting: false,
          error: "",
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
  }, [formId]);

  function updateValue(variable, value) {
    setState((current) => {
      const values = { ...current.values };
      values[variable] = value;
      return { ...current, values };
    });
  }

  async function submitAnswer(event) {
    event.preventDefault();
    const variables = getSubmissionValues(state.fields, state.values);
    setState((current) => ({ ...current, submitting: true, error: "" }));

    try {
      const response = await api.post("/api/forms/" + formId + "/answer", {
        session: state.session,
        secret: state.secret,
        variables,
      });
      if (!mountedRef.current) return;

      const question = response.data;
      const fields = prepareFields(question);
      const isFinal = Boolean(question && question.final);
      let values = {};
      let error = "";
      if (!isFinal) {
        values = getInitialValues(fields);
        error = ATTENTION_ERROR;
      }

      setState((current) => ({
        ...current,
        question,
        fields,
        values,
        submitting: false,
        error,
      }));
    } catch (error) {
      if (!mountedRef.current) return;

      setState((current) => ({
        ...current,
        submitting: false,
        error: getErrorMessage(error),
      }));
    }
  }

  return { state, updateValue, submitAnswer, showValidation: state.error === ATTENTION_ERROR };
}
