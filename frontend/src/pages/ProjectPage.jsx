import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import api from "../api";
import AssignedFormCard from "../components/projects/AssignedFormCard";
import ProjectAccess from "../components/projects/ProjectAccess";

function ProjectPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [assignments, setAssignments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");
  const location = useLocation();
  const reviewRef = useRef(null);
  const completedAssignments = assignments.filter((assignment) => assignment.document?.status === "completed");

  useEffect(() => {
    if (!isLoading && project?.id === projectId && location.hash === "#review-documents") {
      reviewRef.current?.scrollIntoView({ block: "start" });
      reviewRef.current?.focus({ preventScroll: true });
    }
  }, [isLoading, project, projectId, location.hash]);

  async function downloadBundle() {
    setDownloading(true);
    setDownloadError("");
    try {
      const response = await api.get(`/api/projects/${projectId}/documents/bundle`, { responseType: "blob" });
      const match = response.headers["content-disposition"]?.match(/filename\*=UTF-8''([^;]+)/i);
      if (!match) throw new Error("Download filename is missing.");
      const filename = decodeURIComponent(match[1]);
      const file = new File([response.data], filename, { type: "application/zip" });
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      setTimeout(() => {
        link.remove();
        URL.revokeObjectURL(url);
      }, 60000);
    } catch (requestError) {
      let message = "We could not download the documents. Please try again.";
      try {
        const body = requestError.response?.data;
        const data = body instanceof Blob ? JSON.parse(await body.text()) : body;
        if (typeof data?.detail === "string") message = data.detail;
      } catch {
        message = "We could not download the documents. Please try again.";
      }
      setDownloadError(message);
    } finally {
      setDownloading(false);
    }
  }

  useEffect(() => {
    let isCurrent = true;
    setIsLoading(true);
    setError("");
    setDownloadError("");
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
          <p className="autodoc-step-label">Step 1</p>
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
            <p className="autodoc-step-label">Step 2</p>
            <h2 className="bux-h2" id="project-forms-heading">Project forms</h2>
            {assignments.length === 0 ? (
              <p>This project has no forms yet.</p>
            ) : (
              <ul className="autodoc-form-list">
                {assignments.map((assignment) => <AssignedFormCard key={assignment.id} assignment={assignment} />)}
              </ul>
            )}
          </section>
          <section id="review-documents" className="autodoc-review-step" aria-labelledby="review-documents-heading" tabIndex={-1} ref={reviewRef}>
            <p className="autodoc-step-label">Step 3</p>
            <div className="autodoc-project-card autodoc-review-documents">
            <h2 className="bux-h2" id="review-documents-heading">Review and download documents</h2>
            <p className="autodoc-review-disclaimer">TODO</p>
            <h3>Completed documents</h3>
            {completedAssignments.length ? (
              <ul>
                {completedAssignments.map((assignment) => <li key={assignment.id}>{assignment.form.name}</li>)}
              </ul>
            ) : (
              <p className="autodoc-review-empty">No completed documents yet.</p>
            )}
            <button className="bux-button bux-button--primary" type="button" onClick={downloadBundle} disabled={downloading || !completedAssignments.length}>
              {downloading ? "Preparing download..." : "Download document bundle"}
            </button>
            <p role="status">{downloading ? "Preparing completed documents and review information..." : ""}</p>
            {downloadError && <p className="bux-error" role="alert">{downloadError}</p>}
            </div>
          </section>
          <ProjectAccess project={project} onUpdated={setProject} />
        </>
      )}
    </main>
  );
}

export default ProjectPage;
