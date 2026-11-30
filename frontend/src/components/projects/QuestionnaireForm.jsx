import QuestionnaireQuestion from "./QuestionnaireQuestion";

function QuestionnaireSubsection({ subsection, index, values, disabled, onChange }) {
  const headingId = `questionnaire-subsection-${index}`;
  return (
    <section aria-labelledby={headingId} className="autodoc-form-panel">
      <h2 className="bux-h2" id={headingId}>{subsection.name}</h2>
      <div className="autodoc-panel-content">
        {subsection.questions.map((question) => (
          <QuestionnaireQuestion
            key={question.id}
            question={question}
            value={values[question.id] ?? ""}
            disabled={disabled}
            onChange={onChange}
          />
        ))}
      </div>
    </section>
  );
}

export default function QuestionnaireForm({ subsections, values, isSaving, saveMessage, saveError, onChange, onSave }) {
  return (
    <form aria-busy={isSaving} className="autodoc-form autodoc-questionnaire" onSubmit={onSave}>
      {subsections.length === 0 ? (
        <p>There are no questions available for the answers provided.</p>
      ) : (
        subsections.map((subsection, index) => (
          <QuestionnaireSubsection
            key={subsection.name}
            subsection={subsection}
            index={index}
            values={values}
            disabled={isSaving}
            onChange={onChange}
          />
        ))
      )}
      <div className="autodoc-form-actions">
        <button className="bux-button bux-button--primary" aria-disabled={isSaving} type="submit">
          {isSaving ? "Saving..." : "Save questionnaire"}
        </button>
        <p aria-atomic="true" className="autodoc-questionnaire-save-feedback" role="status">
          {isSaving ? "Saving your changes..." : saveMessage}
        </p>
        {saveError && <div className="bux-alert bux-alert--error" role="alert">{saveError}</div>}
      </div>
    </form>
  );
}
