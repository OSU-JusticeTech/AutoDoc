import { useEffect, useMemo, useRef, useState } from "react";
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

function normalizeAnswerValue(answer) {
  if (typeof answer === "string") {
    return answer;
  }

  return Array.isArray(answer) ? JSON.stringify(answer) : "";
}

function parseMultiselectValue(value) {
  if (typeof value !== "string" || value.trim() === "") {
    return [];
  }

  try {
    const parsed = JSON.parse(value);
    return Array.isArray(parsed) && parsed.every((choice) => typeof choice === "string") ? parsed : [];
  } catch {
    return [];
  }
}

function isQuestionVisible(question, values, conditionAnswers) {
  if (!question.show_when) {
    return true;
  }

  return Object.entries(question.show_when).every(([questionId, expectedValue]) => {
    const answer = Object.hasOwn(values, questionId)
      ? values[questionId]
      : normalizeAnswerValue(conditionAnswers[questionId]);
    return answer === expectedValue || parseMultiselectValue(answer).includes(expectedValue);
  });
}

function getSubsections(questions, values, conditionAnswers) {
  const subsections = new Map();

  for (const question of questions) {
    if (!isQuestionVisible(question, values, conditionAnswers)) {
      continue;
    }

    const subsection = question.subsection || "Additional information";
    if (!subsections.has(subsection)) {
      subsections.set(subsection, []);
    }
    subsections.get(subsection).push(question);
  }

  return Array.from(subsections, ([name, subsectionQuestions]) => ({
    name,
    questions: subsectionQuestions,
  }));
}

function QuestionnaireSubsection({ subsection, index, values, disabled, onChange }) {
  const headingId = `questionnaire-subsection-${index}`;
  return (
    <section aria-labelledby={headingId} className="autodoc-form-panel">
      <h2 className="bux-h2" id={headingId}>{subsection.name}</h2>
      <div className="autodoc-panel-content">
        {subsection.questions.map((question) => (
          <QuestionControl
            key={question.id}
            question={question}
            value={values[question.id] ?? ""}
            disabled={disabled}
            onChange={onChange}
          />
        ))}
      </div>
    </section>
  );
}

function QuestionControl({ question, value, disabled, onChange }) {
  const safeQuestionId = question.id.replace(/[^a-zA-Z0-9_-]/g, "-");
  const controlId = `profile-question-${safeQuestionId}`;
  const helpId = `${controlId}-help`;
  const describedBy = question.help_text ? helpId : undefined;

  function clearAnswer(event) {
    event.currentTarget.closest("fieldset").querySelector("input")?.focus();
    onChange(question.id, "");
  }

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

  if (question.question_type === "multiselect") {
    const selectedChoices = parseMultiselectValue(value);

    function handleChoiceChange(choice) {
      const isSelected = selectedChoices.includes(choice);
      const nextChoices = isSelected
        ? selectedChoices.filter((selectedChoice) => selectedChoice !== choice)
        : [...selectedChoices, choice];
      const choicesInOrder = (question.choices || []).filter((option) => nextChoices.includes(option));
      onChange(question.id, choicesInOrder.length === 0 ? "" : JSON.stringify(choicesInOrder));
    }

    return (
      <div className="bux-checkbox bux-form-element">
        <fieldset aria-describedby={describedBy} className="bux-checkbox__fieldset">
          <legend className="bux-legend bux-checkbox__legend">{question.question}</legend>
          {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
          <div className="bux-checkbox__input-spacer">
            {(question.choices || []).map((choice, index) => {
              const choiceId = `${controlId}-${index}`;

              return (
                <div className="bux-checkbox__option" key={`${question.id}-${choice}`}>
                  <input
                    checked={selectedChoices.includes(choice)}
                    disabled={disabled}
                    id={choiceId}
                    name={question.id}
                    onChange={() => handleChoiceChange(choice)}
                    type="checkbox"
                  />
                  <div className="bux-checkbox__option__content">
                    <label htmlFor={choiceId}>{choice}</label>
                  </div>
                </div>
              );
            })}
            {selectedChoices.length > 0 && (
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

  if (question.question_type === "heading") {
    return (
      <div className="autodoc-question-heading">
        <h3 className="bux-h4">{question.question}</h3>
        {question.help_text && <p className="autodoc-question-help">{question.help_text}</p>}
      </div>
    );
  }

  if (question.question_type === "checkbox") {
    return (
      <div className="bux-checkbox bux-form-element">
        <fieldset aria-describedby={describedBy} className="bux-checkbox__fieldset">
          <legend className="bux-legend bux-checkbox__legend">{question.question}</legend>
          {question.help_text && <p className="autodoc-question-help" id={helpId}>{question.help_text}</p>}
          <div>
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
            {value !== "" && (
              <button className="autodoc-clear-answer" type="button" disabled={disabled} aria-label={`Clear answer for ${question.question}`} onClick={clearAnswer}>
                Clear answer
              </button>
            )}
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
  return <ProjectQuestionnaire projectId={projectId} key={projectId} />;
}

function ProjectQuestionnaire({ projectId }) {
  const [project, setProject] = useState(null);
  const [sectionNames, setSectionNames] = useState([]);
  const [selectedSection, setSelectedSection] = useState("");
  const [questions, setQuestions] = useState([]);
  const [conditionAnswers, setConditionAnswers] = useState({});
  const [savedValues, setSavedValues] = useState({});
  const [values, setValues] = useState({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSectionLoading, setIsSectionLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [saveMessage, setSaveMessage] = useState("");
  const [saveError, setSaveError] = useState("");
  const sectionRequestId = useRef(0);
  const tabRefs = useRef({});

  const dirtyQuestionIds = useMemo(
    () => Object.keys(savedValues).filter((questionId) => values[questionId] !== savedValues[questionId]),
    [savedValues, values],
  );
  const dirtySelectedQuestionIds = questions
    .filter((question) => values[question.id] !== savedValues[question.id])
    .map((question) => question.id);
  const hasUnsavedChanges = dirtyQuestionIds.length > 0;
  const subsections = useMemo(
    () => getSubsections(questions, values, conditionAnswers),
    [conditionAnswers, questions, values],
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

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Organization questionnaire";

    async function loadProjectAndSections() {
      try {
        const [projectResponse, sectionsResponse] = await Promise.all([
          api.get(`/api/projects/${projectId}`),
          api.get(`/api/projects/${projectId}/profile-answers/sections`),
        ]);

        if (!isCurrent) {
          return;
        }

        const nextSections = Array.isArray(sectionsResponse.data) ? sectionsResponse.data : [];
        setProject(projectResponse.data);
        setSectionNames(nextSections);
        setIsSectionLoading(nextSections.length > 0);
        setSelectedSection(nextSections[0] || "");
        window.document.title = `AutoDoc - ${projectResponse.data.name} questionnaire`;
      } catch (requestError) {
        if (isCurrent) {
          setError(getRequestErrorMessage(requestError, "We could not load this organization questionnaire."));
        }
      } finally {
        if (isCurrent) {
          setIsLoading(false);
        }
      }
    }

    loadProjectAndSections();

    return () => {
      isCurrent = false;
    };
  }, [projectId]);

  useEffect(() => {
    if (!selectedSection) {
      return undefined;
    }

    let isCurrent = true;
    const requestId = ++sectionRequestId.current;

    async function loadSection() {
      try {
        const response = await api.get(`/api/projects/${projectId}/profile-answers`, {
          params: { section: selectedSection },
        });

        if (!isCurrent || requestId !== sectionRequestId.current) {
          return;
        }

        const responseQuestions = Array.isArray(response.data.questions) ? response.data.questions : [];
        const assignedQuestions = responseQuestions.map((answer) => ({
          ...answer,
          id: answer.question_id,
        }));
        const responseConditionAnswers = response.data.condition_answers || {};

        setQuestions(assignedQuestions);
        setConditionAnswers(responseConditionAnswers);
        setSavedValues((currentValues) => {
          const nextValues = { ...currentValues };
          for (const answer of assignedQuestions) {
            if (!Object.hasOwn(nextValues, answer.id)) {
              nextValues[answer.id] = normalizeAnswerValue(answer.answer);
            }
          }
          return nextValues;
        });
        setValues((currentValues) => {
          const nextValues = { ...currentValues };
          for (const answer of assignedQuestions) {
            if (!Object.hasOwn(nextValues, answer.id)) {
              nextValues[answer.id] = normalizeAnswerValue(answer.answer);
            }
          }
          for (const [questionId, answer] of Object.entries(responseConditionAnswers)) {
            if (!Object.hasOwn(nextValues, questionId)) {
              nextValues[questionId] = normalizeAnswerValue(answer);
            }
          }
          return nextValues;
        });
      } catch (requestError) {
        if (isCurrent && requestId === sectionRequestId.current) {
          setError(getRequestErrorMessage(requestError, "We could not load this questionnaire section."));
        }
      } finally {
        if (isCurrent && requestId === sectionRequestId.current) {
          setIsSectionLoading(false);
        }
      }
    }

    loadSection();

    return () => {
      isCurrent = false;
    };
  }, [projectId, selectedSection]);

  function handleAnswerChange(questionId, nextValue) {
    setValues((currentValues) => ({ ...currentValues, [questionId]: nextValue }));
    setError("");
    setSaveMessage("");
    setSaveError("");
  }

  function selectSection(sectionName) {
    if (sectionName !== selectedSection && !isSaving) {
      sectionRequestId.current += 1;
      setQuestions([]);
      setConditionAnswers({});
      setIsSectionLoading(true);
      setError("");
      setSaveMessage("");
      setSaveError("");
      setSelectedSection(sectionName);
    }
  }

  function handleTabKeyDown(event, index) {
    let nextIndex = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % sectionNames.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + sectionNames.length) % sectionNames.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = sectionNames.length - 1;
    }

    if (nextIndex === null) {
      return;
    }

    event.preventDefault();
    const nextSection = sectionNames[nextIndex];
    selectSection(nextSection);
    requestAnimationFrame(() => tabRefs.current[nextSection]?.focus());
  }

  async function handleSave(event) {
    event.preventDefault();
    if (isSaving) return;
    setSaveError("");

    const visibleQuestionIds = new Set(subsections.flatMap((subsection) => subsection.questions.map((question) => question.id)));
    const selectedQuestionsById = new Map(questions.map((question) => [question.id, question]));
    const answerUpdates = {};
    for (const questionId of dirtySelectedQuestionIds) {
      if (!visibleQuestionIds.has(questionId)) {
        continue;
      }

      const value = values[questionId];
      if (selectedQuestionsById.get(questionId)?.question_type === "multiselect") {
        const selectedChoices = parseMultiselectValue(value);
        answerUpdates[questionId] = selectedChoices.length > 0 ? selectedChoices : null;
      } else {
        answerUpdates[questionId] = typeof value === "string" && value.trim() === "" ? null : value;
      }
    }

    if (Object.keys(answerUpdates).length === 0) {
      setSaveMessage("There are no visible changes to save.");
      return;
    }

    setIsSaving(true);
    setError("");
    setSaveMessage("");

    try {
      const response = await api.put(
        `/api/projects/${projectId}/profile-answers`,
        { answers: answerUpdates },
        { params: { section: selectedSection } },
      );
      const responseQuestions = Array.isArray(response.data.questions) ? response.data.questions : [];
      const savedQuestionIds = new Set(Object.keys(answerUpdates));
      const savedAnswers = {};
      for (const answer of responseQuestions) {
        if (savedQuestionIds.has(answer.question_id)) {
          savedAnswers[answer.question_id] = normalizeAnswerValue(answer.answer);
        }
      }

      setSavedValues((currentValues) => ({ ...currentValues, ...savedAnswers }));
      setValues((currentValues) => ({ ...currentValues, ...savedAnswers }));
      setConditionAnswers(response.data.condition_answers || {});
      setSaveMessage("Your visible changes have been saved.");
    } catch (requestError) {
      setSaveError(getRequestErrorMessage(requestError, "We could not save your changes."));
    } finally {
      setIsSaving(false);
    }
  }

  function handleBackNavigation(event) {
    if (!hasUnsavedChanges || window.confirm("Leave without saving your changes?")) {
      return;
    }

    event.preventDefault();
  }

  return (
    <main id="main-content" tabIndex={-1} className="autodoc-main bux-container">
      {project && (
        <Link className="bux-text-link" onClick={handleBackNavigation} to={`/projects/${projectId}`}>
          <span className="bux-text-link__text">Back to {project.name}</span>
        </Link>
      )}
      {isLoading && <p aria-live="polite">Loading organization questionnaire...</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && project.id === projectId && !isLoading && (
        <>
          <div className="autodoc-page-heading">
            <div>
              <h1 className="bux-h1">Organization questionnaire</h1>
              <p>Save answers here to reuse them across your incorporation forms.</p>
            </div>
            <p role="status" className="autodoc-questionnaire-save-state">{hasUnsavedChanges ? "You have unsaved changes." : ""}</p>
          </div>
          {sectionNames.length === 0 ? (
            <p>There are no organization questions available right now.</p>
          ) : (
            <>
              <div aria-label="Questionnaire sections" className="autodoc-questionnaire-tabs" role="tablist">
                {sectionNames.map((sectionName, index) => {
                  const isSelected = sectionName === selectedSection;
                  const tabId = `questionnaire-tab-${index}`;

                  return (
                    <button
                      aria-controls="questionnaire-panel"
                      aria-selected={isSelected}
                      className="autodoc-questionnaire-tab"
                      disabled={isSaving}
                      id={tabId}
                      key={sectionName}
                      onClick={() => selectSection(sectionName)}
                      onKeyDown={(event) => handleTabKeyDown(event, index)}
                      ref={(element) => { tabRefs.current[sectionName] = element; }}
                      role="tab"
                      tabIndex={isSelected ? 0 : -1}
                      type="button"
                    >
                      {sectionName}
                    </button>
                  );
                })}
              </div>
              <div
                aria-labelledby={`questionnaire-tab-${sectionNames.indexOf(selectedSection)}`}
                className="autodoc-questionnaire-tab-panel"
                id="questionnaire-panel"
                tabIndex={0}
                role="tabpanel"
              >
                {isSectionLoading && <p aria-live="polite">Loading {selectedSection} questions...</p>}
                {!isSectionLoading && questions.length === 0 && !error && (
                  <p>There are no questions in this section right now.</p>
                )}
                {!isSectionLoading && questions.length > 0 && (
                  <form aria-busy={isSaving} className="autodoc-form autodoc-questionnaire" onSubmit={handleSave}>
                    {subsections.length === 0 ? (
                      <p>There are no questions available for the answers provided.</p>
                    ) : (
                      subsections.map((subsection, index) => (
                        <QuestionnaireSubsection
                          key={subsection.name}
                          subsection={subsection}
                          index={index}
                          values={values}
                          disabled={isSaving}
                          onChange={handleAnswerChange}
                        />
                      ))
                    )}
                    <div className="autodoc-form-actions">
                      <button className="bux-button bux-button--primary" aria-disabled={isSaving} type="submit">
                        {isSaving ? "Saving..." : "Save questionnaire"}
                      </button>
                      <p aria-atomic="true" className="autodoc-questionnaire-save-feedback" role="status">
                        {isSaving ? "Saving your changes..." : saveMessage}
                      </p>
                      {saveError && <div className="bux-alert bux-alert--error" role="alert">{saveError}</div>}
                    </div>
                  </form>
                )}
              </div>
            </>
          )}
        </>
      )}
    </main>
  );
}

export default ProjectQuestionnairePage;
