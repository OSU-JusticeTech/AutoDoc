import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";
import FormPage from "./FormPage";

function profileAnswersByField(answers) {
  const answersByField = {};
  for (const answer of answers) {
    answersByField[answer.field_name] = answer.answer;
  }

  return answersByField;
}

function AssignedForm({ assignment, ...formPageProps }) {
  if (assignment.document?.status === "exported") {
    return (
      <section aria-labelledby="exported-document-heading" className="autodoc-form-panel">
        <h2 className="bux-h2" id="exported-document-heading">Document exported</h2>
        <p>This document has already been completed and cannot be edited.</p>
      </section>
    );
  }

  if (!assignment.document && assignment.form.is_available !== true) {
    return (
      <section aria-labelledby="form-unavailable-heading" className="autodoc-form-panel">
        <h2 className="bux-h2" id="form-unavailable-heading">Not added</h2>
        <p>This form is assigned to the project but is not available to complete yet.</p>
      </section>
    );
  }

  return <FormPage {...formPageProps} />;
}

function ProjectFormPage() {
  const { projectId, formId } = useParams();
  const [project, setProject] = useState(null);
  const [assignment, setAssignment] = useState(null);
  const [profileAnswers, setProfileAnswers] = useState({});
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const isMountedRef = useRef(true);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Assigned form";

    async function loadAssignment() {
      try {
        const [projectResponse, assignmentResponse, profileAnswersResponse] = await Promise.all([
          api.get(`/api/projects/${projectId}`),
          api.get(`/api/projects/${projectId}/forms/${formId}`),
          api.get(`/api/projects/${projectId}/forms/${formId}/profile-answers`),
        ]);

        if (!isCurrent) {
          return;
        }

        const answersByField = profileAnswersByField(profileAnswersResponse.data);

        setProject(projectResponse.data);
        setAssignment(assignmentResponse.data);
        setProfileAnswers(answersByField);
        window.document.title = `AutoDoc - ${assignmentResponse.data.form.name}`;
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        const detail = requestError?.response?.data?.detail;
        const message = typeof detail === "string" && detail.trim() !== ""
          ? detail
          : "We could not load this assigned form.";
        setError(message);
      } finally {
        if (isCurrent) {
          setIsLoading(false);
        }
      }
    }

    loadAssignment();

    return () => {
      isCurrent = false;
    };
  }, [projectId, formId]);

  const displayedVersion = assignment ? assignment.form.version.replace(/^v/, "") : "";
  const hasCurrentAssignment = project && assignment && project.id === projectId && assignment.form_id === formId;

  async function refreshProfileAnswers() {
    const response = await api.get(`/api/projects/${projectId}/forms/${formId}/profile-answers`);
    const answersByField = profileAnswersByField(response.data);
    if (isMountedRef.current) {
      setProfileAnswers(answersByField);
    }

    return answersByField;
  }

  function handleBackNavigation(event) {
    const shouldLeave = !hasUnsavedChanges || window.confirm("Leave without saving your changes?");
    if (!shouldLeave) {
      event.preventDefault();
    }
  }

  return (
    <main id="main-content" className="autodoc-main bux-container">
      {isLoading && <p aria-live="polite">Loading assigned form...</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {hasCurrentAssignment && !error && (
        <>
          <Link
            className="bux-text-link"
            onClick={handleBackNavigation}
            to={`/projects/${projectId}`}
          >
            <span className="bux-text-link__text">Back to {project.name}</span>
          </Link>
          <div className="autodoc-page-heading">
            <h1 className="bux-h1">{assignment.form.name}</h1>
            <p className="autodoc-version-label">Version {displayedVersion}</p>
          </div>
          <AssignedForm
            key={`${projectId}-${formId}`}
            assignment={assignment}
            formId={formId}
            projectId={projectId}
            onUnsavedChanges={setHasUnsavedChanges}
            profileAnswers={profileAnswers}
            refreshProfileAnswers={refreshProfileAnswers}
          />
        </>
      )}
    </main>
  );
}

export default ProjectFormPage;
