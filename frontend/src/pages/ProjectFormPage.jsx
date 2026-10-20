import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";
import FormPage from "./FormPage";

function ProjectFormPage() {
  const { projectId, formId } = useParams();
  const [project, setProject] = useState(null);
  const [assignment, setAssignment] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Assigned form";

    async function loadAssignment() {
      try {
        const [projectResponse, assignmentResponse] = await Promise.all([
          api.get(`/api/projects/${projectId}`),
          api.get(`/api/projects/${projectId}/forms/${formId}`),
        ]);

        if (!isCurrent) {
          return;
        }

        setProject(projectResponse.data);
        setAssignment(assignmentResponse.data);
        window.document.title = `AutoDoc - ${assignmentResponse.data.form.name}`;
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        let message = "We could not load this assigned form.";
        if (requestError && requestError.response && requestError.response.data) {
          const detail = requestError.response.data.detail;
          if (typeof detail === "string" && detail.trim() !== "") {
            message = detail;
          }
        }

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

  let displayedVersion = "";
  if (assignment) {
    displayedVersion = assignment.form.version;
    if (displayedVersion.startsWith("v")) {
      displayedVersion = displayedVersion.slice(1);
    }
  }

  return (
    <main id="main-content" className="autodoc-main bux-container">
      {isLoading && <p aria-live="polite">Loading assigned form…</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && assignment && project.id === Number(projectId) && assignment.form_id === formId && !error && (
        <>
          <Link className="bux-text-link" to={`/projects/${projectId}`}><span className="bux-text-link__text">Back to {project.name}</span></Link>
          <div className="autodoc-page-heading">
            <h1 className="bux-h1">{assignment.form.name}</h1>
            <p className="autodoc-version-label">Version {displayedVersion}</p>
          </div>
          {assignment.document && <p className="autodoc-form-status">A saved document exists for this form. This interview does not restore it.</p>}
          {assignment.form.is_available === true ? (
            <FormPage key={`${projectId}-${formId}`} formId={assignment.form_id} />
          ) : (
            <section aria-labelledby="form-unavailable-heading" className="autodoc-form-panel">
              <h2 className="bux-h2" id="form-unavailable-heading">Not implemented</h2>
              <p>This form is assigned to the project but is not available to complete yet.</p>
            </section>
          )}
        </>
      )}
    </main>
  );
}

export default ProjectFormPage;
