import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";
import QuestionnaireForm from "../components/projects/QuestionnaireForm";
import QuestionnaireTabs from "../components/projects/QuestionnaireTabs";
import {
  addMissingAnswers,
  getSubsections,
  getVisibleAnswerUpdates,
  normalizeAnswerValue,
} from "../components/projects/questionnaireValues";

function getRequestErrorMessage(error, fallback) {
  const detail = error?.response?.data?.detail;
  return typeof detail === "string" && detail.trim() !== "" ? detail : fallback;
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

  const hasUnsavedChanges = useMemo(
    () => Object.keys(savedValues).some((questionId) => values[questionId] !== savedValues[questionId]),
    [savedValues, values],
  );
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
        setSavedValues((current) => addMissingAnswers(current, assignedQuestions));
        setValues((current) => addMissingAnswers(current, assignedQuestions, responseConditionAnswers));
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

  async function handleSave(event) {
    event.preventDefault();
    if (isSaving) return;
    setSaveError("");

    const answerUpdates = getVisibleAnswerUpdates(questions, values, savedValues, conditionAnswers);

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
            <QuestionnaireTabs
              sectionNames={sectionNames}
              selectedSection={selectedSection}
              disabled={isSaving}
              onSelect={selectSection}
            >
              {isSectionLoading && <p aria-live="polite">Loading {selectedSection} questions...</p>}
              {!isSectionLoading && questions.length === 0 && !error && (
                <p>There are no questions in this section right now.</p>
              )}
              {!isSectionLoading && questions.length > 0 && (
                <QuestionnaireForm
                  subsections={subsections}
                  values={values}
                  isSaving={isSaving}
                  saveMessage={saveMessage}
                  saveError={saveError}
                  onChange={handleAnswerChange}
                  onSave={handleSave}
                />
              )}
            </QuestionnaireTabs>
          )}
        </>
      )}
    </main>
  );
}

export default ProjectQuestionnairePage;
