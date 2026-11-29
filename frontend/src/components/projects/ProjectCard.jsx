import { Link } from "react-router-dom";
import ProjectDeactivation from "./ProjectDeactivation";

function formatDate(value) {
  if (!value) {
    return null;
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return null;
  }

  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}

function ProjectCard({ project }) {
  const createdDate = formatDate(project.created_at);

  return (
    <li>
      <article className="autodoc-project-card">
        <div>
          <h3 className="bux-heading bux-card__heading">{project.name}</h3>
          <p className="bux-card__body">
            {createdDate && <>Created: {createdDate}<br /></>}
            <ProjectDeactivation project={project} />
          </p>
          <Link className="bux-text-link" to={`/projects/${project.id}`}>
            <span className="bux-text-link__text">{project.deactivated_at ? "View deactivated project" : "Open service recipient's project"}</span>
          </Link>
        </div>
      </article>
    </li>
  );
}

export default ProjectCard;
