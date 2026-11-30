import { parseMultiselectValue } from "./questionnaireValues";

function ChoiceGroup({ question, helpId, disabled, hasAnswer, onChange, children }) {
  function clearAnswer(event) {
    event.currentTarget.closest("fieldset").querySelector("input")?.focus();
    onChange(question.id, "");
  }

  return (
    <div className="bux-checkbox bux-form-element">
      <fieldset aria-describedby={helpId} className="bux-checkbox__fieldset">
        <legend className="bux-legend bux-checkbox__legend">{question.question}</legend>
        {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
        <div className={question.question_type === "multiselect" ? "bux-checkbox__input-spacer" : undefined}>
          {children}
          {hasAnswer && (
            <button
              className="autodoc-clear-answer"
              disabled={disabled}
              aria-label={`Clear answer for ${question.question}`}
              onClick={clearAnswer}
              type="button"
            >
              Clear answer
            </button>
          )}
        </div>
      </fieldset>
    </div>
  );
}

function MultiselectQuestion({ question, controlId, helpId, value, disabled, onChange }) {
  const choices = question.choices || [];
  const selectedChoices = parseMultiselectValue(value);

  function toggleChoice(choice) {
    const nextChoices = selectedChoices.includes(choice)
      ? selectedChoices.filter((selected) => selected !== choice)
      : [...selectedChoices, choice];
    const choicesInOrder = choices.filter((option) => nextChoices.includes(option));
    onChange(question.id, choicesInOrder.length === 0 ? "" : JSON.stringify(choicesInOrder));
  }

  return (
    <ChoiceGroup question={question} helpId={helpId} disabled={disabled} hasAnswer={selectedChoices.length > 0} onChange={onChange}>
      {choices.map((choice, index) => {
        const choiceId = `${controlId}-${index}`;
        return (
          <div className="bux-checkbox__option" key={`${question.id}-${choice}`}>
            <input
              checked={selectedChoices.includes(choice)}
              disabled={disabled}
              id={choiceId}
              name={question.id}
              onChange={() => toggleChoice(choice)}
              type="checkbox"
            />
            <div className="bux-checkbox__option__content">
              <label htmlFor={choiceId}>{choice}</label>
            </div>
          </div>
        );
      })}
    </ChoiceGroup>
  );
}

function YesNoQuestion({ question, controlId, helpId, value, disabled, onChange }) {
  return (
    <ChoiceGroup question={question} helpId={helpId} disabled={disabled} hasAnswer={value !== ""} onChange={onChange}>
      {[["Yes", "true"], ["No", "false"]].map(([label, optionValue]) => (
        <label className="autodoc-radio-option" key={optionValue}>
          <input
            checked={value === optionValue}
            disabled={disabled}
            id={`${controlId}-${optionValue}`}
            name={question.id}
            onChange={() => onChange(question.id, optionValue)}
            type="radio"
          />
          {label}
        </label>
      ))}
    </ChoiceGroup>
  );
}

export default function QuestionnaireQuestion({ question, value, disabled, onChange }) {
  const safeQuestionId = question.id.replace(/[^a-zA-Z0-9_-]/g, "-");
  const controlId = `profile-question-${safeQuestionId}`;
  const helpId = question.help_text ? `${controlId}-help` : undefined;

  if (question.question_type === "heading") {
    return (
      <div className="autodoc-question-heading">
        <h3 className="bux-h4">{question.question}</h3>
        {question.help_text && <p className="autodoc-question-help">{question.help_text}</p>}
      </div>
    );
  }

  if (question.question_type === "multiselect" || question.question_type === "checkbox") {
    const choiceProps = { question, controlId, helpId, value, disabled, onChange };
    if (question.question_type === "multiselect") {
      return <MultiselectQuestion {...choiceProps} />;
    }
    return <YesNoQuestion {...choiceProps} />;
  }

  const inputProps = {
    "aria-describedby": helpId,
    disabled,
    id: controlId,
    name: question.id,
    onChange: (event) => onChange(question.id, event.target.value),
    value,
  };
  const help = question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>;

  if (question.question_type === "textarea") {
    return (
      <div className="bux-text-area bux-form-element">
        <label className="bux-descriptor bux-text-area__label" htmlFor={controlId}>{question.question}</label>
        {help}
        <textarea {...inputProps} className="bux-form-element__control bux-text-area__text-area" />
      </div>
    );
  }

  if (question.question_type === "select") {
    return (
      <div className="bux-selection-dropdown bux-form-element">
        <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={controlId}>{question.question}</label>
        {help}
        <div className="bux-selection-dropdown__input">
          <select {...inputProps}>
            <option value="">Select an option</option>
            {(question.choices || []).map((choice) => (
              <option key={`${question.id}-${choice}`} value={choice}>{choice}</option>
            ))}
          </select>
        </div>
      </div>
    );
  }

  return (
    <div className="bux-text-field bux-form-element">
      <label className="bux-descriptor bux-text-field__label" htmlFor={controlId}>{question.question}</label>
      {help}
      <input
        {...inputProps}
        className="bux-form-element__control bux-text-field__input"
        type={question.question_type === "date" ? "date" : "text"}
      />
    </div>
  );
}
