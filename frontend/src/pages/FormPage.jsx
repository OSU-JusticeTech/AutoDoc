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
    return !valueToShow;
  }

  return valueToShow === "";
}

function getFieldId(variable, index, type) {
  const safeVariable = String(variable).replace(/[^a-zA-Z0-9_-]/g, "-");
  return "autodoc-" + type + "-" + safeVariable + "-" + index;
}

function RequiredMarker({ className }) {
  return <span className={className}> (required)</span>;
}

function FieldError({ id, className }) {
  return (
    <span className={className} id={id}>
      <span className="visually-hidden" data-chrome-nvda-support>
        error
      </span>
      Required
    </span>
  );
}

function RawQuestion({ question }) {
  return <pre className="autodoc-raw-question">{JSON.stringify(question, null, 2)}</pre>;
}

function SelectionField({ variable, label, choices, valueToShow, isRequired, isMissing, onChange, index }) {
  const id = getFieldId(variable, index, "selection");
  const errorId = id + "-error";
  const describedBy = isMissing ? errorId : undefined;
  const inputClass = isMissing
    ? "bux-selection-dropdown__input bux-selection-dropdown__input--error"
    : "bux-selection-dropdown__input";

  return (
    <div className="bux-selection-dropdown bux-form-element">
      <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={id}>
        {label}
        {isRequired && <RequiredMarker className="bux-required bux-selection-dropdown__required" />}
      </label>
      {isMissing && <FieldError className="bux-error bux-selection-dropdown__error-message" id={errorId} />}
      <div className={inputClass}>
        <select
          id={id}
          name={variable}
          value={valueToShow}
          onChange={(event) => onChange(variable, event.target.value)}
          required={isRequired}
          aria-describedby={describedBy}
          aria-invalid={isMissing}
        >
          <option value="">Select an option</option>
          {choices.map((choice) => (
            <option key={variable + "-" + choice.value} value={choice.value}>
              {choice.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}

function CheckboxField({ variable, label, valueToShow, isRequired, isMissing, onChange, index }) {
  const id = getFieldId(variable, index, "checkbox");
  const optionId = id + "-option";
  const errorId = id + "-error";
  const fieldsetClass = isMissing
    ? "bux-checkbox__fieldset bux-checkbox__fieldset--error"
    : "bux-checkbox__fieldset";
  const optionClass = isMissing
    ? "bux-checkbox__option bux-checkbox__option--error"
    : "bux-checkbox__option";

  return (
    <div className="bux-checkbox bux-form-element">
      <fieldset
        id={id}
        className={fieldsetClass}
        name={variable}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
      >
        <legend className="bux-legend bux-checkbox__legend">
          {label}
          {isRequired && <RequiredMarker className="bux-required bux-checkbox__required" />}
        </legend>
        {isMissing && <FieldError className="bux-error bux-checkbox__error-message" id={errorId} />}
        <div className="bux-checkbox__input-spacer">
          <div className={optionClass}>
            <input
              id={optionId}
              type="checkbox"
              name={variable}
              checked={Boolean(valueToShow)}
              onChange={(event) => onChange(variable, event.target.checked)}
              required={isRequired}
            />
            <div className="bux-checkbox__option__content">
              <label htmlFor={optionId}>Yes</label>
            </div>
          </div>
        </div>
      </fieldset>
    </div>
  );
}

function TextAreaField({ variable, label, valueToShow, isRequired, isMissing, onChange, index }) {
  const id = getFieldId(variable, index, "textarea");
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-form-element__control bux-text-area__text-area bux-text-area__text-area--error"
    : "bux-form-element__control bux-text-area__text-area";

  return (
    <div className="bux-text-area bux-form-element">
      <label className="bux-descriptor bux-text-area__label" htmlFor={id}>
        {label}
        {isRequired && <RequiredMarker className="bux-required bux-text-area__required" />}
      </label>
      {isMissing && <FieldError className="bux-error bux-text-area__error-message" id={errorId} />}
      <textarea
        id={id}
        className={inputClass}
        name={variable}
        value={valueToShow}
        onChange={(event) => onChange(variable, event.target.value)}
        required={isRequired}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
      />
    </div>
  );
}

function TextField({ variable, label, valueToShow, isRequired, isMissing, onChange, index }) {
  const id = getFieldId(variable, index, "text");
  const errorId = id + "-error";
  const inputClass = isMissing
    ? "bux-form-element__control bux-text-field__input bux-text-field__input--error"
    : "bux-form-element__control bux-text-field__input";

  return (
    <div className="bux-text-field bux-form-element">
      <label className="bux-descriptor bux-text-field__label" htmlFor={id}>
        {label}
        {isRequired && <RequiredMarker className="bux-required bux-text-field__required" />}
      </label>
      {isMissing && <FieldError className="bux-error bux-text-field__error-message" id={errorId} />}
      <input
        id={id}
        className={inputClass}
        type="text"
        name={variable}
        value={valueToShow}
        onChange={(event) => onChange(variable, event.target.value)}
        required={isRequired}
        aria-describedby={isMissing ? errorId : undefined}
        aria-invalid={isMissing}
      />
    </div>
  );
}

function FieldInput({ field, index, value, onChange, showValidation }) {
  const variable = getVariable(field, index);
  const label = getLabel(field, variable);
  const choices = getChoices(field.choices);
  const valueToShow = getValueToShow(field, value);
  const isRequired = field.required !== false;
  const isMissing = isMissingRequired(field, valueToShow, showValidation);
  const props = { variable, label, valueToShow, isRequired, isMissing, onChange, index };

  if (choices.length > 0) {
    return <SelectionField {...props} choices={choices} />;
  }

  if (isCheckbox(field)) {
    return <CheckboxField {...props} />;
  }

  if (isMultiline(field)) {
    return <TextAreaField {...props} />;
  }

  return <TextField {...props} />;
}

function SectionHeading({ title }) {
  if (!title) return null;

  return <h2 className="bux-h2 autodoc-section-heading">{title}</h2>;
}

function StatusAlert({ message }) {
  return (
    <div className="bux-alert bux-alert--error" role="alert">
      <div className="bux-alert__icon" aria-hidden="true"></div>
      <div className="bux-alert__message">
        <div className="bux-alert__message-title">Some fields need attention</div>
        <div className="bux-alert__message-text">{message}</div>
      </div>
    </div>
  );
}

function FinalQuestion({ question }) {
  return (
    <div className="autodoc-form-panel autodoc-final-card" role="group" aria-roledescription="Card" aria-label="Form complete">
      <div className="autodoc-panel-content">
        <h1 className="bux-h1">Form complete</h1>
        <div>Your form response was accepted and has been generated.</div>
        {question.downloadUrl && (
          <a className="bux-button autodoc-card-toggle" href={question.downloadUrl} rel="noreferrer" target="_blank">
            Download document
          </a>
        )}
      </div>
    </div>
  );
}

function FormPage({ formId }) {
  const [state, setState] = useState(initialState);
  useEffect(() => {
    let cancelled = false;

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
      <div className="autodoc-form-panel autodoc-loading-card" role="status">
        <div>Loading form…</div>
      </div>
    );
  }

  return (
    <div className="autodoc-stack">
      {state.error && <StatusAlert message={state.error} />}

      {isFinal && <FinalQuestion question={state.question} />}

      {!isFinal && state.question && (
        <div className="autodoc-form-panel autodoc-form-card" role="group" aria-roledescription="Card" aria-label={getQuestionText(state.question)}>
          <div className="autodoc-panel-content">
            <h1 className="bux-h1">{getQuestionText(state.question)}</h1>

            {fields.length > 0 ? (
              <form className="autodoc-form" onSubmit={submitAnswer}>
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

                <div className="autodoc-form-actions">
                  <button
                    className="bux-button"
                    type="submit"
                    disabled={state.submitting || !state.session}
                    aria-disabled={state.submitting || !state.session}
                  >
                    Continue
                  </button>
                </div>
              </form>
            ) : (
              <RawQuestion question={state.question} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default FormPage;
