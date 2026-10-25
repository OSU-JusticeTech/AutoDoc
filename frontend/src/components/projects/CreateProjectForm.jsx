import { useState } from "react";
import api from "../../api";

function CreateProjectForm({ onCreated }) {
  const [name, setName] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    const projectName = name.trim();
    if (!projectName) {
      setError("Enter a Service Recipient name.");
      return;
    }

    setIsSubmitting(true);
    setError("");

    try {
      const response = await api.post("/api/projects", { name: projectName });
      onCreated(response.data);
    } catch (requestError) {
      let message = "We could not create this service recipient project. Please try again.";
      if (requestError && requestError.response && requestError.response.data) {
        const detail = requestError.response.data.detail;
        if (typeof detail === "string" && detail.trim() !== "") {
          message = detail;
        }
      }

      setError(message);
      setIsSubmitting(false);
    }
  }

  return (
    <form className="autodoc-create-project bux-form" onSubmit={handleSubmit}>
      <div className="bux-form-element">
        <label className="bux-form-element__label" htmlFor="project-name">Service recipient name</label>
        <input
          className="bux-form-element__control"
          id="project-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          disabled={isSubmitting}
          required
        />
      </div>
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      <button className="bux-button bux-button--primary" disabled={isSubmitting} type="submit">
        {isSubmitting ? "Creating project..." : "Create project"}
      </button>
    </form>
  );
}

export default CreateProjectForm;
