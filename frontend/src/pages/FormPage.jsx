import { useEffect } from "react";
import FieldInput from "../components/forms/FieldInput";
import FinalQuestion from "../components/forms/FinalQuestion";
import { RawQuestion, SectionHeading } from "../components/forms/QuestionDisplay";
import StatusAlert from "../components/forms/StatusAlert";
import useFormInterview from "../hooks/useFormInterview";

function FormPage({ formId, projectId, onUnsavedChanges, profileAnswers }) {
  const {
    state,
    updateValue,
    submitAnswer,
    saveProgress,
    hasUnsavedChanges,
    showValidation,
  } = useFormInterview(formId, projectId);
  const fields = state.fields;
  const isFinal = Boolean(state.question && state.question.final);
  const cannotSave = !state.question || state.saving || state.submitting || state.hasUnmappedFields;
  let questionText = "Form question";
  if (state.question) {
    questionText =
      state.question.question ||
      state.question.title ||
      state.question.questionText ||
      state.question.questionName ||
      questionText;
  }

  let saveStateMessage = state.saveMessage;
  if (state.saving) {
    saveStateMessage = "Saving progress…";
  } else if (hasUnsavedChanges) {
    saveStateMessage = state.saveMessage
      ? "Your earlier progress has been saved. You have unsaved changes."
      : "You have unsaved changes.";
  }

  useEffect(() => {
    onUnsavedChanges(hasUnsavedChanges);
  }, [hasUnsavedChanges, onUnsavedChanges]);

  if (!state.question && !state.error) {
    return (
      <div className="autodoc-form-panel autodoc-loading-card" role="status">
        <div>Loading form…</div>
      </div>
    );
  }

  return (
    <div className="autodoc-stack">
      <section className="autodoc-form-panel autodoc-form-save" aria-label="Save form progress">
        <div className="autodoc-panel-content">
          <button
            className="bux-button bux-button--primary"
            disabled={cannotSave}
            onClick={saveProgress}
            type="button"
          >
            {state.saving ? "Saving…" : "Save form progress"}
          </button>
          <p aria-live="polite" className="autodoc-questionnaire-save-state">
            {saveStateMessage}
          </p>
        </div>
      </section>

      {state.error && <StatusAlert message={state.error} />}
      {state.saveError && <StatusAlert message={state.saveError} />}
      {state.hasUnmappedFields && (
        <StatusAlert message="This form contains a field without a Docassemble variable name. Progress cannot be saved." />
      )}

      {isFinal && <FinalQuestion question={state.question} />}

      {!isFinal && state.question && (
        <div
          className="autodoc-form-panel autodoc-form-card"
          role="group"
          aria-roledescription="Card"
          aria-label={questionText}
        >
          <div className="autodoc-panel-content">
            <h2 className="bux-h1">{questionText}</h2>

            {fields.length > 0 ? (
              <form className="autodoc-form" onSubmit={submitAnswer}>
                {fields.map((field) => {
                  if (field.note) {
                    return <SectionHeading key={"note-" + field.index} title={field.note} />;
                  }

                  return (
                    <FieldInput
                      key={(field.variable || "unmapped") + "-" + field.index}
                      field={field}
                      index={field.index}
                      value={field.variable ? state.values[field.variable] : undefined}
                      onChange={updateValue}
                      profileAnswers={profileAnswers}
                      showValidation={showValidation}
                    />
                  );
                })}

                <div className="autodoc-form-actions">
                  <button
                    className="bux-button"
                    type="submit"
                    disabled={state.submitting || state.saving}
                    aria-disabled={state.submitting || state.saving}
                  >
                    Continue
                  </button>
                </div>
              </form>
            ) : (
              <RawQuestion question={state.question} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default FormPage;
