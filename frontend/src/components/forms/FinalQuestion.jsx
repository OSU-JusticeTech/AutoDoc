import { Link } from "react-router-dom";

export default function FinalQuestion({ projectId }) {
  return (
    <section className="autodoc-form-panel autodoc-final-card" aria-labelledby="interview-complete">
      <div className="autodoc-panel-content">
        <div className="autodoc-completion-heading">
          <h2 className="bux-h1" id="interview-complete" tabIndex={-1}>Form complete</h2>
          <p>Your document has been generated and saved to this project.</p>
        </div>
        <Link className="bux-button bux-button--primary" to={`/projects/${projectId}#review-documents`}>
          Review and download documents
        </Link>
      </div>
    </section>
  );
}
