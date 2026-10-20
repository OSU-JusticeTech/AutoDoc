import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";

function getRequestErrorMessage(error, fallback) {
  if (error && error.response && error.response.data) {
    const detail = error.response.data.detail;
    if (typeof detail === "string" && detail.trim() !== "") {
      return detail;
    }
  }

  return fallback;
}

function getSections(questions, values) {
  const groupedQuestions = new Map();

  for (const question of questions) {
    const isVisible = !question.show_when || Object.entries(question.show_when).every(
      ([questionId, expectedValue]) => values[questionId] === expectedValue,
    );

    if (!isVisible) {
      continue;
    }

    const sectionName = question.section || "Organization Profile";
    if (!groupedQuestions.has(sectionName)) {
      groupedQuestions.set(sectionName, {
        name: sectionName,
        sortOrder: question.sort_order,
        questions: [],
      });
    }
    groupedQuestions.get(sectionName).questions.push(question);
  }

  return Array.from(groupedQuestions.values());
}

function QuestionControl({ question, value, disabled, onChange }) {
  const safeQuestionId = question.id.replace(/[^a-zA-Z0-9_-]/g, "-");
  const controlId = `profile-question-${safeQuestionId}`;
  const helpId = `${controlId}-help`;
  const describedBy = question.help_text ? helpId : undefined;

  if (question.question_type === "textarea") {
    return (
      <div className="bux-text-area bux-form-element">
        <label className="bux-descriptor bux-text-area__label" htmlFor={controlId}>{question.question}</label>
        {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
        <textarea
          aria-describedby={describedBy}
          className="bux-form-element__control bux-text-area__text-area"
          disabled={disabled}
          id={controlId}
          name={question.id}
          onChange={(event) => onChange(question.id, event.target.value)}
          value={value}
        />
      </div>
    );
  }

  if (question.question_type === "select") {
    return (
      <div className="bux-selection-dropdown bux-form-element">
        <label className="bux-descriptor bux-selection-dropdown__label" htmlFor={controlId}>{question.question}</label>
        {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
        <div className="bux-selection-dropdown__input">
          <select
            aria-describedby={describedBy}
            disabled={disabled}
            id={controlId}
            name={question.id}
            onChange={(event) => onChange(question.id, event.target.value)}
            value={value}
          >
            <option value="">Select an option</option>
            {(question.choices || []).map((choice) => (
              <option key={`${question.id}-${choice}`} value={choice}>{choice}</option>
            ))}
          </select>
        </div>
      </div>
    );
  }

  if (question.question_type === "checkbox") {
    return (
      <div className="bux-checkbox bux-form-element">
        <fieldset aria-describedby={describedBy} className="bux-checkbox__fieldset">
          <legend className="bux-legend bux-checkbox__legend">{question.question}</legend>
          {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
          <div className="bux-checkbox__input-spacer">
            <div className="bux-checkbox__option">
              <input
                checked={value === "true"}
                disabled={disabled}
                id={controlId}
                name={question.id}
                onChange={(event) => onChange(question.id, event.target.checked ? "true" : "false")}
                type="checkbox"
              />
              <div className="bux-checkbox__option__content">
                <label htmlFor={controlId}>Yes</label>
              </div>
              {value !== "" && (
                <button
                  className="autodoc-clear-answer"
                  disabled={disabled}
                  onClick={() => onChange(question.id, "")}
                  type="button"
                >
                  Clear answer
                </button>
              )}
            </div>
          </div>
        </fieldset>
      </div>
    );
  }

  return (
    <div className="bux-text-field bux-form-element">
      <label className="bux-descriptor bux-text-field__label" htmlFor={controlId}>{question.question}</label>
      {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
      <input
        aria-describedby={describedBy}
        className="bux-form-element__control bux-text-field__input"
        disabled={disabled}
        id={controlId}
        name={question.id}
        onChange={(event) => onChange(question.id, event.target.value)}
        type={question.question_type === "date" ? "date" : "text"}
        value={value}
      />
    </div>
  );
}

function ProjectQuestionnairePage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [savedValues, setSavedValues] = useState({});
  const [values, setValues] = useState({});
  const [savedAnswers, setSavedAnswers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [saveMessage, setSaveMessage] = useState("");

  const dirtyQuestionIds = questions
    .filter((question) => (values[question.id] || "") !== (savedValues[question.id] || ""))
    .map((question) => question.id);
  const hasUnsavedChanges = dirtyQuestionIds.length > 0;
  const sections = useMemo(() => getSections(questions, values), [questions, values]);
  const disabledAnswers = savedAnswers.filter((answer) => answer.is_enabled === false);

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

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Organization questionnaire";

    async function loadQuestionnaire() {
      try {
        const [projectResponse, questionsResponse, answersResponse] = await Promise.all([
          api.get(`/api/projects/${projectId}`),
          api.get("/api/profile-questions"),
          api.get(`/api/projects/${projectId}/profile-answers`),
        ]);

        if (!isCurrent) {
          return;
        }

        const answerValues = {};
        for (const answer of answersResponse.data) {
          answerValues[answer.question_id] = answer.answer;
        }

        setProject(projectResponse.data);
        setQuestions(questionsResponse.data);
        setSavedAnswers(answersResponse.data);
        setSavedValues(answerValues);
        setValues(answerValues);
        window.document.title = `AutoDoc - ${projectResponse.data.name} questionnaire`;
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        setError(getRequestErrorMessage(requestError, "We could not load this organization questionnaire."));
      } finally {
        if (isCurrent) {
          setIsLoading(false);
        }
      }
    }

    loadQuestionnaire();

    return () => {
      isCurrent = false;
    };
  }, [projectId]);

  function handleAnswerChange(questionId, nextValue) {
    setValues((currentValues) => ({ ...currentValues, [questionId]: nextValue }));
    setError("");
    setSaveMessage("");
  }

  async function handleSave(event) {
    event.preventDefault();

    const visibleQuestionIds = new Set(sections.flatMap((section) => section.questions.map((question) => question.id)));
    const answerUpdates = {};
    for (const questionId of dirtyQuestionIds) {
      if (!visibleQuestionIds.has(questionId)) {
        continue;
      }

      const value = values[questionId] || "";
      answerUpdates[questionId] = typeof value === "string" && value.trim() === "" ? null : value;
    }

    if (Object.keys(answerUpdates).length === 0) {
      setSaveMessage("There are no visible changes to save.");
      return;
    }

    setIsSaving(true);
    setError("");
    setSaveMessage("");

    try {
      const response = await api.put(`/api/projects/${projectId}/profile-answers`, { answers: answerUpdates });
      const updatedSavedValues = {};
      for (const answer of response.data) {
        updatedSavedValues[answer.question_id] = answer.answer;
      }
      const savedQuestionIds = new Set(Object.keys(answerUpdates));

      setSavedAnswers(response.data);
      setSavedValues(updatedSavedValues);
      setValues((currentValues) => {
        const nextValues = { ...updatedSavedValues };
        for (const questionId of dirtyQuestionIds) {
          if (!savedQuestionIds.has(questionId)) {
            nextValues[questionId] = currentValues[questionId];
          }
        }
        return nextValues;
      });
      setSaveMessage("Your visible changes have been saved.");
    } catch (requestError) {
      setError(getRequestErrorMessage(requestError, "We could not save your changes. Your unsaved answers are still available."));
    } finally {
      setIsSaving(false);
    }
  }

  function handleBackNavigation(event) {
    if (!hasUnsavedChanges || window.confirm("You have unsaved questionnaire changes. Leave without saving them?")) {
      return;
    }

    event.preventDefault();
  }

  return (
    <main id="main-content" className="autodoc-main bux-container">
      {project && (
        <Link className="bux-text-link" onClick={handleBackNavigation} to={`/projects/${projectId}`}>
          <span className="bux-text-link__text">Back to {project.name}</span>
        </Link>
      )}
      {isLoading && <p aria-live="polite">Loading organization questionnaire…</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && project.id === Number(projectId) && !isLoading && (
        <>
          <div className="autodoc-page-heading">
            <div>
              <h1 className="bux-h1">Organization questionnaire</h1>
              <p>Save organization details once for the forms assigned to {project.name}.</p>
            </div>
            <p aria-live="polite" className="autodoc-questionnaire-save-state">
              {isSaving ? "Saving changes…" : hasUnsavedChanges ? "You have unsaved changes." : saveMessage}
            </p>
          </div>
          {questions.length === 0 ? (
            <p>There are no organization questions available right now.</p>
          ) : (
            <form className="autodoc-form autodoc-questionnaire" onSubmit={handleSave}>
              {sections.map((section) => {
                const sectionId = `questionnaire-section-${section.sortOrder}-${section.name.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
                return (
                  <section aria-labelledby={sectionId} className="autodoc-form-panel" key={section.name}>
                    <h2 className="bux-h2" id={sectionId}>{section.name}</h2>
                    <div className="autodoc-panel-content">
                      {section.questions.map((question) => (
                        <QuestionControl
                          disabled={isSaving}
                          key={question.id}
                          onChange={handleAnswerChange}
                          question={question}
                          value={values[question.id] || ""}
                        />
                      ))}
                    </div>
                  </section>
                );
              })}
              <div className="autodoc-form-actions">
                <button className="bux-button bux-button--primary" disabled={isSaving || !hasUnsavedChanges} type="submit">
                  {isSaving ? "Saving…" : "Save questionnaire"}
                </button>
              </div>
            </form>
          )}
          {disabledAnswers.length > 0 && (
            <section aria-labelledby="saved-disabled-answers-heading" className="autodoc-form-panel autodoc-read-only-answers">
              <h2 className="bux-h2" id="saved-disabled-answers-heading">Previously saved answers</h2>
              <p>These questions are no longer active and cannot be edited here.</p>
              <dl>
                {disabledAnswers.map((answer) => (
                  <div key={answer.question_id}>
                    <dt>{answer.question}</dt>
                    <dd>{answer.answer === "true" ? "Yes" : answer.answer === "false" ? "No" : answer.answer}</dd>
                  </div>
                ))}
              </dl>
            </section>
          )}
        </>
      )}
    </main>
  );
}

export default ProjectQuestionnairePage;
