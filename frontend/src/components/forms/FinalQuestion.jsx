import { Link } from "react-router-dom";

export default function FinalQuestion({ projectId }) {
  return (
    <div className="autodoc-form-panel autodoc-final-card" role="group" aria-roledescription="Card" aria-label="Form complete">
      <div className="autodoc-panel-content">
        <div className="autodoc-completion-heading">
          <h2 className="bux-h1">Form complete</h2>
          <p>Your document has been generated and saved to this project.</p>
        </div>
        <Link className="bux-button bux-button--primary" to={`/projects/${projectId}#review-documents`}>
          Review and download documents
        </Link>
      </div>
    </div>
  );
}
