import FieldInput from "./FieldInput";

function SectionHeading({ title }) {
  if (!title) return null;

  return <h3 className="bux-h2 autodoc-section-heading">{title}</h3>;
}

function RawQuestion({ question }) {
  return <pre className="autodoc-raw-question">{JSON.stringify(question, null, 2)}</pre>;
}

export default function QuestionDisplay({
  state,
  isBusy,
  submitAnswer,
  updateValue,
  profileAnswers,
  showValidation,
}) {
  const { question, fields, values, lockActive, submitting } = state;
  const questionText = question.question || question.title ||
    question.questionText || question.questionName || "Form question";
  const cannotEdit = isBusy || !lockActive;

  function renderField(field) {
    if (field.note) {
      return <SectionHeading key={"note-" + field.index} title={field.note} />;
    }

    return (
      <FieldInput
        key={(field.variable || "unmapped") + "-" + field.index}
        field={field}
        index={field.index}
        value={field.variable ? values[field.variable] : undefined}
        onChange={updateValue}
        profileAnswers={profileAnswers}
        showValidation={showValidation}
        disabled={cannotEdit}
      />
    );
  }

  return (
    <section className="autodoc-form-panel autodoc-form-card" aria-labelledby="interview-question">
      <div className="autodoc-panel-content">
        <h2 id="interview-question" tabIndex={-1} className="bux-h1">{questionText}</h2>

        {fields.length > 0 ? (
          <form className="autodoc-form" onSubmit={submitAnswer}>
            {fields.map(renderField)}
            <div className="autodoc-form-actions">
              <button
                className="bux-button"
                type="submit"
                disabled={!lockActive}
                aria-disabled={cannotEdit}
              >
                {submitting ? "Continuing..." : "Continue"}
              </button>
            </div>
          </form>
        ) : (
          <RawQuestion question={question} />
        )}
      </div>
    </section>
  );
}
