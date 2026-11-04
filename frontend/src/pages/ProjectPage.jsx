import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api";
import AssignedFormCard from "../components/projects/AssignedFormCard";
import ProjectAccess from "../components/projects/ProjectAccess";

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
      {isLoading && <p aria-live="polite">Loading Service Recipient project...</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && project.id === projectId && !error && (
        <>
          <div className="autodoc-page-heading">
            <h1 className="bux-h1">{project.name}</h1>
          </div>
          <section className="autodoc-project-card autodoc-questionnaire-card" aria-labelledby="questionnaire-heading">
            <div>
              <h2 className="bux-h2" id="questionnaire-heading">Organization questionnaire</h2>
              <p>Questionnaire that helps organize repetitive fields across incorporation forms</p>
            </div>
            <Link className="bux-button bux-button--primary" to={`/projects/${projectId}/questionnaire`}>
              Open questionnaire
            </Link>
          </section>
          <section aria-labelledby="project-forms-heading">
            <h2 className="bux-h2" id="project-forms-heading">Project forms</h2>
            {assignments.length === 0 ? (
              <p>This project has no forms yet.</p>
            ) : (
              <ul className="autodoc-form-list">
                {assignments.map((assignment) => <AssignedFormCard key={assignment.id} assignment={assignment} />)}
              </ul>
            )}
          </section>
          <ProjectAccess project={project} onUpdated={setProject} />
        </>
      )}
    </main>
  );
}

export default ProjectPage;
