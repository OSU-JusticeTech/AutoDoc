import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import api from "../api";
import ProjectWorkflow from "../components/projects/ProjectWorkflow";
import ProjectAccess from "../components/projects/ProjectAccess";
import ProjectDeactivation from "../components/projects/ProjectDeactivation";

function ProjectPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState(null);
  const [assignments, setAssignments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState("");
  const [downloadError, setDownloadError] = useState("");
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState(null);
  const location = useLocation();
  const reviewRef = useRef(null);

  useEffect(() => {
    if (!isLoading && project?.id === projectId && location.hash === "#review-documents") {
      reviewRef.current?.scrollIntoView({ block: "start" });
      reviewRef.current?.focus({ preventScroll: true });
    }
  }, [isLoading, project, projectId, location.hash]);

  useEffect(() => {
    let isCurrent = true;
    setIsLoading(true);
    setError("");
    setDownloadError("");
    window.document.title = "AutoDoc - Service Recipient project";

    async function loadProject() {
      try {
        const projectResponse = await api.get(`/api/projects/${projectId}`);
        if (!isCurrent) return;
        const forms = projectResponse.data.deactivated_at
          ? []
          : (await api.get(`/api/projects/${projectId}/forms`)).data;

        if (!isCurrent) {
          return;
        }

        setProject(projectResponse.data);
        setAssignments(forms);
        window.document.title = `AutoDoc - ${projectResponse.data.name}`;
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        const detail = requestError?.response?.data?.detail;
        const message = typeof detail === "string" && detail.trim() !== ""
          ? detail
          : "We could not load this Service Recipient project.";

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
  }, [projectId, revision]);

  function refreshProject() {
    setRevision((value) => value + 1);
  }

  function refreshCleanupStatus() {
    setNotice(null);
    refreshProject();
  }

  function refreshAfterFailure(message) {
    setNotice({ projectId, message });
    refreshProject();
  }

  async function downloadDocuments(documentId = null) {
    setDownloading(documentId || "bundle");
    setDownloadError("");
    try {
      const path = documentId ? `${documentId}/download` : "bundle";
      const response = await api.get(`/api/projects/${projectId}/documents/${path}`, { responseType: "blob" });
      const match = response.headers["content-disposition"]?.match(/filename\*=UTF-8''([^;]+)/i);
      if (!match) throw new Error("Download filename is missing.");
      const filename = decodeURIComponent(match[1]);
      const file = new File([response.data], filename, { type: documentId ? "application/pdf" : "application/zip" });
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
      if ([410, 503].includes(requestError.response?.status)) {
        refreshAfterFailure(message);
      } else {
        setDownloadError(message);
      }
    } finally {
      setDownloading("");
    }
  }

  const projectReady = project && project.id === projectId && !isLoading && !error;

  return (
    <main id="main-content" className="autodoc-main bux-container autodoc-project-page">
      <Link className="bux-text-link" to="/">
        <span className="bux-text-link__text">Back to Service Recipient projects</span>
      </Link>
      {isLoading && <p aria-live="polite">Loading Service Recipient project...</p>}
      {notice?.projectId === projectId && <p role="alert">{notice.message}</p>}
      {error && (
        <div className="bux-alert bux-alert--error" role="alert">
          <div className="autodoc-project-error">
            <span>{error}</span>
            <button className="bux-button bux-button--small" type="button" onClick={refreshProject}>
              Refresh project
            </button>
          </div>
        </div>
      )}
      {projectReady && (
        <>
          <div className="autodoc-page-heading">
            <div>
              <h1 className="bux-h1">{project.name}</h1>
              <p><ProjectDeactivation project={project} /></p>
            </div>
          </div>
          {project.cleanup_action && (
            <p role="status">
              Cleanup is pending. Access to project content is closed. The application will retry automatically.{" "}
              <button type="button" onClick={refreshCleanupStatus}>Refresh project</button>
            </p>
          )}
        </>
      )}
      {projectReady && !project.deactivated_at && (
        <ProjectWorkflow
          projectId={projectId}
          assignments={assignments}
          downloading={downloading}
          downloadError={downloadError}
          onDownload={downloadDocuments}
          reviewRef={reviewRef}
        />
      )}
      {projectReady && (
        <ProjectAccess
          key={project.id}
          project={project}
          onUpdated={setProject}
          onUnavailable={refreshAfterFailure}
        />
      )}
    </main>
  );
}

export default ProjectPage;
