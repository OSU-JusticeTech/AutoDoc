import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import CreateProjectForm from "../components/projects/CreateProjectForm";
import ProjectCard from "../components/projects/ProjectCard";
import AssistantsSection from "../components/projects/AssistantsSection";
import useAuth from "../hooks/useAuth";

function ProjectListPage() {
  const { user } = useAuth();
  const [projects, setProjects] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    let isCurrent = true;
    window.document.title = "AutoDoc - Service recipient projects";

    async function loadProjects() {
      try {
        const response = await api.get("/api/projects");

        if (!isCurrent) {
          return;
        }

        setProjects(response.data);
      } catch (requestError) {
        if (!isCurrent) {
          return;
        }

        let message = "We could not load service recipient projects.";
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

    loadProjects();

    return () => {
      isCurrent = false;
    };
  }, []);

  function handleCreated(project) {
    navigate(`/projects/${project.id}`);
  }


  return (
    <main id="main-content" className="autodoc-main bux-container">
      {user.is_admin && <AssistantsSection />}
      <h1 className="bux-h1">Service recipient projects</h1>
      <div className="autodoc-project-layout">
        <section aria-labelledby="project-list-heading">
          <h2 className="bux-h2" id="project-list-heading">Your projects</h2>
          {isLoading && <p aria-live="polite">Loading projects...</p>}
          {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
          {!isLoading && !error && projects.length === 0 && <p>No projects yet. Create one to get started.</p>}
          {!isLoading && !error && projects.length > 0 && (
            <ul className="autodoc-project-list">
              {projects.map((project) => <ProjectCard key={project.id} project={project} />)}
            </ul>
          )}
        </section>
        <section aria-labelledby="create-project-heading">
          <h2 className="bux-h2" id="create-project-heading">Create a project</h2>
          <CreateProjectForm onCreated={handleCreated} />
        </section>
      </div>
    </main>
  );
}

export default ProjectListPage;
