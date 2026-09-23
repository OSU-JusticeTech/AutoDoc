import { useEffect, useState } from "react";
import api from "../api";

const ATTENTION_ERROR = "Some fields need attention and contain errors.";

const initialState = {
  session: "",
  secret: null,
  question: null,
  values: {},
  submitting: false,
  error: "",
};

function getQuestionText(question) {
  if (!question) return "Form question";
  if (question.question) return question.question;
  if (question.title) return question.title;
  if (question.questionText) return question.questionText;
  if (question.questionName) return question.questionName;
  return "Form question";
}

function getFields(question) {
  if (!question) return [];
  if (!Array.isArray(question.fields)) return [];
  return question.fields;
}

function getVariable(field, index) {
  if (field.variable_name) return field.variable_name;
  if (field.variable) return field.variable;
  if (field.name) return field.name;
  if (field.field) return field.field;
  if (field.id) return field.id;
  return "field_" + (index + 1);
}

function getLabel(field, variable) {
  if (field.label) return field.label;
  if (field.text) return field.text;
  if (field.question) return field.question;
  return variable;
}

function getFieldKind(field) {
  if (field.field_type) return field.field_type.toLowerCase();
  if (field.datatype) return field.datatype.toLowerCase();
  if (field.type) return field.type.toLowerCase();
  if (field.input_type) return field.input_type.toLowerCase();
  return "";
}

function isCheckbox(field) {
  const kind = getFieldKind(field);
  if (kind.indexOf("yesno") !== -1) return true;
  if (kind.indexOf("checkbox") !== -1) return true;
  if (kind.indexOf("boolean") !== -1) return true;
  return kind === "yes/no";
}

function isMultiline(field) {
  if (field.multiline) return true;
  if (field.inputtype === "area") return true;

  const kind = getFieldKind(field);
  if (kind.indexOf("textarea") !== -1) return true;
  return kind.indexOf("multiline") !== -1;
}

function getChoices(choices) {
  const result = [];

  if (Array.isArray(choices)) {
    for (const choice of choices) {
      if (choice && typeof choice === "object") {
        let value = choice.value;
        if (value === undefined) value = choice.key;
        if (value === undefined) value = choice.id;
        if (value === undefined) value = choice.label;
        if (value === undefined) value = choice.name;

        let label = choice.label;
        if (label === undefined) label = choice.name;
        if (label === undefined) label = choice.text;
        if (label === undefined) label = value;

        result.push({
          value: value,
          label: label,
          selected: Boolean(choice.selected),
        });
      } else {
        result.push({
          value: choice,
          label: choice,
          selected: false,
        });
      }
    }
  } else if (choices && typeof choices === "object") {
    for (const value in choices) {
      result.push({
        value: value,
        label: choices[value],
        selected: false,
      });
    }
  }

  return result;
}

function getFieldInitialValue(field) {
  if (field.default !== undefined && field.default !== null) {
    return field.default;
  }

  const choices = getChoices(field.choices);
  for (const choice of choices) {
    if (choice.selected) {
      return choice.value;
    }
  }

  return undefined;
}

function getNoteText(field) {
  if (field.note) return field.note;
  if (field.datatype === "note" && field.label) return field.label;
  if (field.datatype === "html" && field.label) return field.label;
  return "";
}

function getQuestionValues(question) {
  const values = {};
  const fields = getFields(question);

  for (let index = 0; index < fields.length; index += 1) {
    const field = fields[index];
    if (getNoteText(field)) continue;

    const value = getFieldInitialValue(field);
    if (value !== undefined) {
      values[getVariable(field, index)] = value;
    }
  }

  return values;
}

function getSubmissionValues(question, values) {
  const submitted = {};
  const fields = getFields(question);

  for (let index = 0; index < fields.length; index += 1) {
    const field = fields[index];
    if (getNoteText(field)) continue;

    const variable = getVariable(field, index);
    if (values[variable] !== undefined) {
      submitted[variable] = values[variable];
    } else if (isCheckbox(field)) {
      submitted[variable] = false;
    } else {
      submitted[variable] = "";
    }
  }

  return submitted;
}

function isFinalQuestion(question) {
  return Boolean(question && question.final);
}

function getErrorMessage(error) {
  const data = error && error.response ? error.response.data : null;
  const detail = data ? data.detail : null;

  if (typeof detail === "string") return detail;
  if (detail) return JSON.stringify(detail);
  if (error && error.message) return error.message;
  return "Something went wrong.";
}

function getValueToShow(field, value) {
  if (value !== undefined && value !== null) {
    return value;
  }

  const initialValue = getFieldInitialValue(field);
  if (initialValue !== undefined && initialValue !== null) {
    return initialValue;
  }

  return "";
}

function isMissingRequired(field, valueToShow, showValidation) {
  if (!showValidation) return false;
  if (field.required === false) return false;

  if (isCheckbox(field)) {
    return !Boolean(valueToShow);
  }

  return valueToShow === "";
}

function getLabelClass(isMissing) {
  if (isMissing) {
    return "block text-sm font-medium text-red-800";
  }

  return "block text-sm font-medium text-gray-800";
}

function getInputClass(isMissing) {
  let className = "mt-2 w-full rounded-sm border px-3 py-2 text-gray-900 outline-none focus:border-red-700";

  if (isMissing) {
    className += " border-red-700 bg-red-50";
  } else {
    className += " border-gray-300 bg-white";
  }

  return className;
}

function RequiredText({ show }) {
  if (!show) return null;
  return <span className="mt-1 block text-xs font-medium text-red-700">Required</span>;
}

function RawQuestion({ question }) {
  return (
    <pre className="mt-4 max-h-96 overflow-auto rounded-md border border-gray-300 bg-gray-50 p-4 text-left text-sm text-gray-800">
      {JSON.stringify(question, null, 2)}
    </pre>
  );
}

function FieldInput({ field, index, value, onChange, showValidation }) {
  const variable = getVariable(field, index);
  const label = getLabel(field, variable);
  const choices = getChoices(field.choices);
  const valueToShow = getValueToShow(field, value);
  const isRequired = field.required !== false;
  const isMissing = isMissingRequired(field, valueToShow, showValidation);
  const labelClass = getLabelClass(isMissing);
  const inputClass = getInputClass(isMissing);

  if (choices.length > 0) {
    return (
      <label className={labelClass}>
        {label}
        <select
          className={inputClass}
          name={variable}
          value={valueToShow}
          onChange={(event) => onChange(variable, event.target.value)}
          required={isRequired}
        >
          <option value="">Select an option</option>
          {choices.map((choice) => (
            <option key={variable + "-" + choice.value} value={choice.value}>
              {choice.label}
            </option>
          ))}
        </select>
        <RequiredText show={isMissing} />
      </label>
    );
  }

  if (isCheckbox(field)) {
    let checkboxClass = "h-4 w-4 rounded-sm text-red-700 focus:ring-red-700";
    if (isMissing) {
      checkboxClass += " border-red-700";
    } else {
      checkboxClass += " border-gray-300";
    }

    return (
      <div>
        <label className={isMissing ? "flex items-center gap-3 text-sm font-medium text-red-800" : "flex items-center gap-3 text-sm font-medium text-gray-800"}>
          <input
            className={checkboxClass}
            type="checkbox"
            name={variable}
            checked={Boolean(valueToShow)}
            onChange={(event) => onChange(variable, event.target.checked)}
            required={isRequired}
          />
          {label}
        </label>
        <RequiredText show={isMissing} />
      </div>
    );
  }

  if (isMultiline(field)) {
    return (
      <label className={labelClass}>
        {label}
        <textarea
          className={inputClass + " min-h-28"}
          name={variable}
          value={valueToShow}
          onChange={(event) => onChange(variable, event.target.value)}
          required={isRequired}
        />
        <RequiredText show={isMissing} />
      </label>
    );
  }

  return (
    <label className={labelClass}>
      {label}
      <input
        className={inputClass}
        type="text"
        name={variable}
        value={valueToShow}
        onChange={(event) => onChange(variable, event.target.value)}
        required={isRequired}
      />
      <RequiredText show={isMissing} />
    </label>
  );
}

function SectionHeading({ title }) {
  if (!title) return null;

  return (
    <h2 className="border-b border-gray-300 pb-2 pt-6 text-lg font-semibold text-gray-950 first:pt-0">
      {title}
    </h2>
  );
}

function FinalQuestion({ question }) {
  return (
    <div className="rounded-md p-6 text-center">
      <h2 className="text-xl font-semibold text-gray-950">Form complete</h2>
      <p className="mt-2 text-gray-700">Your form response was accepted.</p>
      {question.downloadUrl && (
        <a
          className="mt-6 inline-flex rounded-md border border-red-700 bg-red-700 px-4 py-2 font-medium text-white hover:bg-red-800"
          href={question.downloadUrl}
          rel="noreferrer"
          target="_blank"
        >
          Download document
        </a>
      )}
    </div>
  );
}

function FormPage({ formId }) {
  const [state, setState] = useState(initialState);

  useEffect(() => {
    let cancelled = false;

    setState({ ...initialState });

    async function loadQuestion() {
      try {
        const response = await api.get("/api/forms/" + formId + "/question");

        if (cancelled) return;

        setState({
          session: response.data.session,
          secret: response.data.secret || null,
          question: response.data.question,
          values: getQuestionValues(response.data.question),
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
    };
  }, [formId]);

  const fields = getFields(state.question);
  const isFinal = isFinalQuestion(state.question);
  const showValidation = state.error === ATTENTION_ERROR;

  function updateValue(variable, value) {
    setState((current) => ({
      ...current,
      values: {
        ...current.values,
        [variable]: value,
      },
    }));
  }

  async function submitAnswer(event) {
    event.preventDefault();
    setState((current) => ({ ...current, submitting: true, error: "" }));

    try {
      const response = await api.post("/api/forms/" + formId + "/answer", {
        session: state.session,
        secret: state.secret,
        variables: getSubmissionValues(state.question, state.values),
      });

      const nextQuestion = response.data;
      const nextIsFinal = isFinalQuestion(nextQuestion);

      setState((current) => ({
        ...current,
        question: nextQuestion,
        values: nextIsFinal ? {} : getQuestionValues(nextQuestion),
        submitting: false,
        error: nextIsFinal ? "" : ATTENTION_ERROR,
      }));
    } catch (error) {
      setState((current) => ({
        ...current,
        submitting: false,
        error: getErrorMessage(error),
      }));
    }
  }

  if (!state.question && !state.error) {
    return (
      <div className="rounded-md p-6 text-left text-gray-700">
        Loading form…
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {state.error && (
        <div className="rounded-sm border border-red-700 bg-white p-4 text-left text-sm text-red-700">
          {state.error}
        </div>
      )}

      {isFinal && <FinalQuestion question={state.question} />}

      {!isFinal && state.question && (
        <div className="rounded-md p-6 text-left">
          <h1 className="text-2xl font-semibold text-gray-950">{getQuestionText(state.question)}</h1>

          {fields.length > 0 ? (
            <form className="mt-6 space-y-5" onSubmit={submitAnswer}>
              {fields.map((field, index) => {
                const note = getNoteText(field);
                if (note) {
                  return <SectionHeading key={"note-" + index} title={note} />;
                }

                const variable = getVariable(field, index);
                return (
                  <FieldInput
                    key={variable + "-" + index}
                    field={field}
                    index={index}
                    value={state.values[variable]}
                    onChange={updateValue}
                    showValidation={showValidation}
                  />
                );
              })}

              <button
                className="rounded-md border border-red-700 bg-red-700 px-4 py-2 font-medium text-white hover:bg-red-800 disabled:cursor-not-allowed disabled:border-gray-300 disabled:bg-gray-300"
                type="submit"
                disabled={state.submitting || !state.session}
              >
                {state.submitting ? "Continuing…" : "Continue"}
              </button>
            </form>
          ) : (
            <RawQuestion question={state.question} />
          )}
        </div>
      )}
    </div>
  );
}

export default FormPage;
