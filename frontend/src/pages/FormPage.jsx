import { useEffect } from "react";
import FieldInput from "../components/forms/FieldInput";
import FinalQuestion from "../components/forms/FinalQuestion";
import { RawQuestion, SectionHeading } from "../components/forms/QuestionDisplay";
import StatusAlert from "../components/forms/StatusAlert";
import useFormInterview from "../hooks/useFormInterview";

function FormPage({ formId, projectId, onUnsavedChanges, profileAnswers, refreshProfileAnswers }) {
  const {
    state,
    updateValue,
    submitAnswer,
    saveProgress,
    resetDocument,
    syncFromQuestionnaire,
    hasUnsavedChanges,
    showValidation,
  } = useFormInterview(formId, projectId);
  const fields = state.fields;
  const isFinal = Boolean(state.question && state.question.final);
  const isBusy = state.saving || state.submitting || state.resetting || state.syncing;
  const cannotSave = !state.question || isBusy || state.hasUnmappedFields;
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
    saveStateMessage = "Saving progress...";
  } else if (state.resetting) {
    saveStateMessage = "Resetting document...";
  } else if (!state.savedSession && state.question) {
    saveStateMessage = "Progress has not been saved yet.";
  } else if (hasUnsavedChanges) {
    saveStateMessage = state.saveMessage
      ? "Your earlier progress has been saved. You have unsaved changes."
      : "You have unsaved changes.";
  }

  useEffect(() => {
    onUnsavedChanges(hasUnsavedChanges);
  }, [hasUnsavedChanges, onUnsavedChanges]);

  function handleResetDocument() {
    if (window.confirm("Reset this document? All saved form progress will be cleared.")) {
      resetDocument();
    }
  }

  if (!state.question && !state.error) {
    return (
      <div className="autodoc-form-panel autodoc-loading-card" role="status">
        <div>Loading form...</div>
      </div>
    );
  }

  return (
    <div className="autodoc-stack">
      <section className="autodoc-form-save" aria-label="Form actions">
        <div className="autodoc-form-save-actions">
          <button
            className="bux-button"
            disabled={cannotSave}
            onClick={saveProgress}
            type="button"
          >
            {state.saving ? "Saving..." : "Save form progress"}
          </button>
          <button
            className="bux-button autodoc-form-save-secondary"
            disabled={!state.question || isBusy}
            onClick={() => syncFromQuestionnaire(refreshProfileAnswers)}
            type="button"
          >
            {state.syncing ? "Syncing..." : "Sync From Questionaire"}
          </button>
          <button
            className="bux-button autodoc-form-save-secondary autodoc-form-reset"
            disabled={isBusy}
            onClick={handleResetDocument}
            type="button"
          >
            {state.resetting ? "Resetting..." : "Reset document"}
          </button>
        </div>
        <p aria-live="polite" className="autodoc-questionnaire-save-state">
          {saveStateMessage}
        </p>
        {state.syncMessage && <p aria-live="polite" className="autodoc-questionnaire-save-state">{state.syncMessage}</p>}
      </section>

      {state.error && <StatusAlert message={state.error} />}
      {state.saveError && <StatusAlert message={state.saveError} />}
      {state.hasUnmappedFields && (
        <StatusAlert message="This form contains a field without a Docassemble variable name. Progress cannot be saved." />
      )}

      {isFinal && (
        <FinalQuestion
          formId={formId}
          interviewToken={state.interviewToken}
          projectId={projectId}
          question={state.question}
        />
      )}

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
                      disabled={isBusy}
                    />
                  );
                })}

                <div className="autodoc-form-actions">
                  <button
                    className="bux-button"
                    type="submit"
                    disabled={isBusy}
                    aria-disabled={isBusy}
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
