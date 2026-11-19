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
  const [downloading, setDownloading] = useState("");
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
      setDownloadError(message);
    } finally {
      setDownloading("");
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
    <main id="main-content" className="autodoc-main bux-container autodoc-project-page">
      <Link className="bux-text-link" to="/"><span className="bux-text-link__text">Back to Service Recipient projects</span></Link>
      {isLoading && <p aria-live="polite">Loading Service Recipient project...</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {project && project.id === projectId && !error && (
        <>
          <div className="autodoc-page-heading">
            <h1 className="bux-h1">{project.name}</h1>
          </div>
          <section className="autodoc-project-instructions" aria-labelledby="project-instructions-heading">
            <h2 className="bux-h2" id="project-instructions-heading">How to use this tool</h2>
            <ol>
              <li>Step 1: Fill out the organization questionnaire</li>
              <li>Step 2: Sync and preview the formation documents</li>
              <li>Step 3: Generate the formation documents</li>
            </ol>
          </section>
          <section aria-labelledby="questionnaire-heading">
            <h2 className="bux-h2" id="questionnaire-heading">1. Organization questionnaire</h2>
            <div className="autodoc-project-card autodoc-questionnaire-card">
              <p>Complete this guided questionnaire to provide the information for the nonprofit formation documents.</p>
              <Link className="bux-button bux-button--primary" to={`/projects/${projectId}/questionnaire`}>
                Open questionnaire
              </Link>
            </div>
          </section>
          <section aria-labelledby="project-forms-heading">
            <h2 className="bux-h2" id="project-forms-heading">2. Sync and preview formation documents</h2>
            {assignments.length === 0 ? (
              <p>This project has no forms yet.</p>
            ) : (
              <ul className="autodoc-form-list">
                {assignments.map((assignment) => <AssignedFormCard key={assignment.id} assignment={assignment} />)}
              </ul>
            )}
          </section>
          <section id="review-documents" className="autodoc-review-step" aria-labelledby="review-documents-heading" tabIndex={-1} ref={reviewRef}>
            <h2 className="bux-h2" id="review-documents-heading">3. Generate formation documents</h2>
            <div className="autodoc-project-card autodoc-review-documents">
              <p>These documents must be thoroughly reviewed by you and an EBLC professor. Pay close attention to the following:</p>
              <ul className="autodoc-review-warnings">
                <li><strong>Name:</strong> Check that the organization’s name does not infringe on any trademarks.</li>
                <li><strong>Purpose:</strong> Ensure that the organization’s purpose statement is specific to its charitable mission and avoids commercial activity that could prevent the IRS from granting tax-exempt status.</li>
                <li><strong>Relationship with another entity:</strong> Examine any entities related to the organization, including the entities’ purpose, leadership, location, and for-profit/nonprofit status. Nonprofits can run into challenges if they are too related to other entities, especially for-profit entities.</li>
                <li><strong>Attestation check boxes:</strong> Form 1023-EZ includes several boxes that must be checked to attest that the organization meets certain requirements. Review Form 1023-EZ to ensure that the organization meets these requirements and that the attestation check boxes are completed.</li>
              </ul>
              <ul className="autodoc-generation-list">
                {completedAssignments.map((assignment) => (
                  <li key={assignment.id}>
                    <div>
                      <h3>{assignment.form.name}</h3>
                    </div>
                    <button
                      className="bux-button bux-button--small"
                      type="button"
                      aria-label={`Download ${assignment.form.name}`}
                      onClick={() => downloadDocuments(assignment.document.id)}
                      disabled={Boolean(downloading)}
                      aria-busy={downloading === assignment.document.id}
                    >
                      {downloading === assignment.document.id ? "Downloading..." : "Download"}
                    </button>
                  </li>
                ))}
              </ul>
              {!completedAssignments.length && <p>No completed documents yet.</p>}
              <button className="bux-button bux-button--primary" type="button" onClick={() => downloadDocuments()} disabled={Boolean(downloading) || !completedAssignments.length} aria-busy={downloading === "bundle"}>
                {downloading === "bundle" ? "Downloading..." : "Download document bundle"}
              </button>
              {downloadError && <p className="bux-error" role="alert">{downloadError}</p>}
            </div>
          </section>
          <section className="autodoc-project-next-steps" aria-labelledby="next-steps-heading">
            <h2 className="bux-h2" id="next-steps-heading">4. Next steps</h2>
            <div className="autodoc-project-card">
              <p>The generated documents must be reviewed thoroughly by you and an EBLC professor. Once the formation documents have been reviewed, edited, and finalized, the next step is to file them.</p>
              <ul>
                <li>Form 532B can be filed via mail or online at <a href="https://bsportal.ohiosos.gov/">https://bsportal.ohiosos.gov/</a>.</li>
                <li>Form SS-4 can be filed via mail or fax. Alternatively, you can use the generated Form SS-4 as reference to complete an online application: <a href="https://www.irs.gov/ein">https://www.irs.gov/ein</a>.</li>
                <li>Form 1023-EZ can only be filed online at <a href="https://www.pay.gov/public/login">https://www.pay.gov/public/login</a> (type “1023-EZ” into the search box). Please use the generated Form 1023-EZ as reference to complete the online form.</li>
                <li>Charitable registration with the Ohio Attorney General can only be done online at <a href="https://charitableregistration.ohioattorneygeneral.gov/Default.asp">https://charitableregistration.ohioattorneygeneral.gov/Default.asp</a>. Please use the generated documents as reference to create an account and answer the registration questions.</li>
              </ul>
            </div>
          </section>
          <ProjectAccess project={project} onUpdated={setProject} />
        </>
      )}
    </main>
  );
}

export default ProjectPage;
