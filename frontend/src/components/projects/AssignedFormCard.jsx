import { useState } from "react";
import { Link } from "react-router-dom";

function getProgress(document) {
  if (!document) {
    return "Not started";
  }

  if (document.status === "exported") {
    return "Exported";
  }

  if (document.status === "completed") {
    return "Complete";
  }

  return "In progress";
}

function AssignedFormCard({ assignment }) {
  const [showDescription, setShowDescription] = useState(false);
  const descriptionId = `form-description-${assignment.id}`;
  const description = assignment.form.description || "No description is available for this form.";
  let displayedVersion = assignment.form.version;
  if (displayedVersion.startsWith("v")) {
    displayedVersion = displayedVersion.slice(1);
  }

  const isAvailable = assignment.form.is_available === true;

  return (
    <li>
      <article className="autodoc-assigned-form-card">
        <div className="autodoc-assigned-form-heading">
          <h3>{assignment.form.name}</h3>
          <div className="autodoc-assigned-form-meta">
            <span>Version {displayedVersion}</span>
            <span>{isAvailable ? getProgress(assignment.document) : "Not added"}</span>
          </div>
        </div>
        <div className="autodoc-assigned-form-actions">
          <button
            className="bux-button bux-button--small"
            type="button"
            aria-expanded={showDescription}
            aria-controls={descriptionId}
            onClick={() => setShowDescription(!showDescription)}
          >
            {showDescription ? "Hide details" : "About this form"}
          </button>
          {isAvailable && (
            <Link className="bux-text-link" to={`/projects/${assignment.project_id}/forms/${assignment.form_id}`}>
              <span className="bux-text-link__text">Open form</span>
            </Link>
          )}
        </div>
        <div className="autodoc-form-description" id={descriptionId} hidden={!showDescription}>
          <p>{description}</p>
        </div>
      </article>
    </li>
  );
}

export default AssignedFormCard;
