import { Link } from "react-router-dom";
import AssignedFormCard from "./AssignedFormCard";

function DocumentReview({ assignments, downloading, downloadError, onDownload, reviewRef }) {
  const completedAssignments = assignments.filter((assignment) => assignment.document?.status === "completed");

  return (
    <section
      id="review-documents"
      className="autodoc-review-step"
      aria-labelledby="review-documents-heading"
      tabIndex={-1}
      ref={reviewRef}
    >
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
                onClick={() => onDownload(assignment.document.id)}
                disabled={Boolean(downloading)}
                aria-busy={downloading === assignment.document.id}
              >
                {downloading === assignment.document.id ? "Downloading..." : "Download"}
              </button>
            </li>
          ))}
        </ul>
        {!completedAssignments.length && <p>No completed documents yet.</p>}
        <button
          className="bux-button bux-button--primary"
          type="button"
          onClick={() => onDownload()}
          disabled={Boolean(downloading) || !completedAssignments.length}
          aria-busy={downloading === "bundle"}
        >
          {downloading === "bundle" ? "Downloading..." : "Download document bundle"}
        </button>
        {downloadError && <p className="bux-error" role="alert">{downloadError}</p>}
      </div>
    </section>
  );
}

function ProjectNextSteps() {
  return (
    <section className="autodoc-project-next-steps" aria-labelledby="next-steps-heading">
      <h2 className="bux-h2" id="next-steps-heading">4. Next steps</h2>
      <div className="autodoc-project-card">
        <p>The generated documents must be reviewed thoroughly by you and an EBLC professor. Once the formation documents have been reviewed, edited, and finalized, the next step is to file them.</p>
        <p>
          <strong>Form 532B:</strong> File by mail or online at <a href="https://bsportal.ohiosos.gov/">https://bsportal.ohiosos.gov/</a>.
        </p>
        <p>
          <strong>Form SS-4:</strong> File by mail or fax. Alternatively, use the generated Form SS-4 as a reference to complete the online application at <a href="https://www.irs.gov/ein">https://www.irs.gov/ein</a>.
        </p>
        <p>
          <strong>Form 1023-EZ:</strong> File online only at <a href="https://www.pay.gov/public/login">https://www.pay.gov/public/login</a> (type “1023-EZ” into the search box). Use the generated Form 1023-EZ as a reference to complete the online form.
        </p>
        <p>
          <strong>Charitable registration with the Ohio Attorney General:</strong> Register online only at <a href="https://charitableregistration.ohioattorneygeneral.gov/Default.asp">https://charitableregistration.ohioattorneygeneral.gov/Default.asp</a>. Use the generated documents as a reference to create an account and answer the registration questions.
        </p>
      </div>
    </section>
  );
}

export default function ProjectWorkflow({ projectId, assignments, downloading, downloadError, onDownload, reviewRef }) {
  return (
    <>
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
            {assignments.map((assignment) => (
              <AssignedFormCard key={assignment.id} assignment={assignment} />
            ))}
          </ul>
        )}
      </section>
      <DocumentReview
        assignments={assignments}
        downloading={downloading}
        downloadError={downloadError}
        onDownload={onDownload}
        reviewRef={reviewRef}
      />
      <ProjectNextSteps />
    </>
  );
}
