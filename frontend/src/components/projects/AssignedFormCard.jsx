import { useState } from "react";
import { Link } from "react-router-dom";

const DESCRIPTION_LIMIT = 240;

function getProgress(document) {
  if (!document) {
    return "Not started";
  }

  if (document.status === "exported") {
    return "Exported";
  }

  return "In progress";
}

function AssignedFormCard({ assignment }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const description = assignment.form.description || "No description is available for this form.";
  const canToggleDescription = description.length > DESCRIPTION_LIMIT;
  const visibleDescription = isExpanded ? description : description.slice(0, DESCRIPTION_LIMIT);
  let displayedVersion = assignment.form.version;
  if (displayedVersion.startsWith("v")) {
    displayedVersion = displayedVersion.slice(1);
  }

  const isAvailable = assignment.form.is_available === true;

  return (
    <li>
      <article className="autodoc-project-card">
        <div>
          <h3 className="bux-heading bux-card__heading">{assignment.form.name}</h3>
          <p className="bux-card__body autodoc-version-label">Version {displayedVersion}</p>
          <div className="autodoc-form-description">
            <p className="bux-card__body">
              {visibleDescription}{canToggleDescription && !isExpanded ? "…" : ""}
            </p>
            {canToggleDescription && (
              <button
                aria-expanded={isExpanded}
                className="autodoc-card-toggle"
                onClick={() => setIsExpanded(!isExpanded)}
                type="button"
              >
                {isExpanded ? "Show less" : "Show more"}
              </button>
            )}
          </div>
          <div className="autodoc-form-card-footer">
            {isAvailable ? (
              <>
                <p className="bux-card__body autodoc-form-status"><strong>Progress:</strong> {getProgress(assignment.document)}</p>
                <Link className="bux-text-link" to={`/projects/${assignment.project_id}/forms/${assignment.form_id}`}>
                  <span className="bux-text-link__text">Open form</span>
                </Link>
              </>
            ) : (
              <p className="bux-card__body autodoc-form-status"><strong>Status:</strong> Not implemented</p>
            )}
          </div>
        </div>
      </article>
    </li>
  );
}

export default AssignedFormCard;
