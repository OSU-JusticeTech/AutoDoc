import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";
import AssignedFormCard from "../components/projects/AssignedFormCard";

function ProjectPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [assignments, setAssignments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Service Recipient project";

    async function loadProject() {
      try {
        const [projectResponse, assignmentsResponse] = await Promise.all([
          api.get(`/api/projects/${projectId}`),
          api.get(`/api/projects/${projectId}/forms`),
        ]);

        if (!isCurrent) {
          return;
        }

        setProject(projectResponse.data);
        setAssignments(assignmentsResponse.data);
        window.document.title = `AutoDoc - ${projectResponse.data.name}`;
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        let message = "We could not load this Service Recipient project.";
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

    loadProject();

    return () => {
      isCurrent = false;
    };
  }, [projectId]);

  return (
    <main id="main-content" className="autodoc-main bux-container">
      <Link className="bux-text-link" to="/"><span className="bux-text-link__text">Back to Service Recipient projects</span></Link>
      {isLoading && <p aria-live="polite">Loading Service Recipient project…</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && project.id === Number(projectId) && !error && (
        <>
          <div className="autodoc-page-heading">
            <h1 className="bux-h1">{project.name}</h1>
            <Link className="bux-text-link" to={`/projects/${projectId}/questionnaire`}>
              <span className="bux-text-link__text">Organization questionnaire</span>
            </Link>
          </div>
          <section aria-labelledby="assigned-forms-heading">
            <h2 className="bux-h2" id="assigned-forms-heading">Assigned forms</h2>
            {assignments.length === 0 ? (
              <p>No forms are assigned to this Service Recipient project.</p>
            ) : (
              <ul className="autodoc-form-list">
                {assignments.map((assignment) => <AssignedFormCard key={assignment.id} assignment={assignment} />)}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}

export default ProjectPage;
