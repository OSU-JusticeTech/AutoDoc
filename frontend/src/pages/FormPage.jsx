import { useEffect, useRef } from "react";
import FieldInput from "../components/forms/FieldInput";
import FinalQuestion from "../components/forms/FinalQuestion";
import { RawQuestion, SectionHeading } from "../components/forms/QuestionDisplay";
import StatusAlert from "../components/forms/StatusAlert";
import useFormInterview from "../hooks/useFormInterview";
import QuestionnaireSyncDialog from "../components/forms/QuestionnaireSyncDialog";

function FormPage({ formId, projectId, onUnsavedChanges, profileAnswers, refreshProfileAnswers }) {
  const {
    state,
    updateValue,
    submitAnswer,
    saveProgress,
    resetDocument,
    syncFromQuestionnaire,
    cancelSync,
    confirmSync,
    hasUnsavedChanges,
    showValidation,
    retryLock,
  } = useFormInterview(formId, projectId);
  const fields = state.fields;
  const isFinal = Boolean(state.question && state.question.final);
  const isBusy = state.saving || state.submitting || state.resetting || state.syncing;
  const cannotSave = !state.question || !state.lockActive || state.hasUnmappedFields;
  const interviewRef = useRef(null);
  const previousQuestion = useRef(null);
  useEffect(() => {
    if (previousQuestion.current && state.question && previousQuestion.current !== state.question) {
      const interview = interviewRef.current;
      const invalid = interview?.querySelector('[aria-invalid="true"]');
      const target = invalid?.matches("fieldset") ? invalid.querySelector("input") : invalid;
      (target || interview?.querySelector(".autodoc-panel-content h2"))?.focus();
    }
    previousQuestion.current = state.question;
  }, [state.question]);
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

  const canSync = state.question && state.lockActive && !isBusy;

  function handleSync() {
    if (canSync) syncFromQuestionnaire(refreshProfileAnswers);
  }

  function handleResetDocument() {
    if (isBusy) return;
    if (window.confirm("Reset this document and erase its saved progress?")) {
      resetDocument();
    }
  }

  if (!state.question && !state.error && !state.lockError) {
    return (
      <div className="autodoc-form-panel autodoc-loading-card" role="status">
        <div>Loading form...</div>
      </div>
    );
  }

  return (
    <div className="autodoc-stack autodoc-interview" ref={interviewRef}>
      <section className="autodoc-form-save" aria-label="Form actions">
        <div className="autodoc-form-save-actions">
          {!isFinal && (
            <>
              <button
                className="bux-button"
                disabled={cannotSave}
                aria-disabled={cannotSave || isBusy}
                onClick={saveProgress}
                type="button"
              >
                {state.saving ? "Saving..." : "Save form progress"}
              </button>
              <button
                className="bux-button autodoc-form-save-secondary"
                aria-disabled={!canSync}
                onClick={handleSync}
                type="button"
              >
                {state.syncing ? "Syncing..." : "Sync from questionnaire"}
              </button>
            </>
          )}
          <button
            className="bux-button autodoc-form-save-secondary autodoc-form-reset"
            disabled={!state.lockActive}
            aria-disabled={!state.lockActive || isBusy}
            onClick={handleResetDocument}
            type="button"
          >
            {state.resetting ? "Resetting..." : "Reset document"}
          </button>
        </div>
        <p aria-live="polite" className="autodoc-questionnaire-save-state">
          {saveStateMessage}
        </p>
        <p role="status" className="autodoc-questionnaire-save-state">{state.syncMessage}</p>
      </section>

      {state.error && <StatusAlert message={state.error} />}
      {state.saveError && <StatusAlert message={state.saveError} />}
      {state.lockError && (
        <section className="autodoc-lock-alert bux-alert bux-alert--error" role="alert">
          <div className="bux-alert__icon" aria-hidden="true"></div>
          <div className="bux-alert__message">
            <div className="bux-alert__message-title">Document is locked</div>
            <div className="bux-alert__message-text">{state.lockError}</div>
            <button className="bux-button autodoc-lock-retry" onClick={retryLock} type="button">
              Retry
            </button>
          </div>
        </section>
      )}
      {state.hasUnmappedFields && (
        <StatusAlert message="This form contains a field without a Docassemble variable name. Progress cannot be saved." />
      )}

      {isFinal && <FinalQuestion projectId={projectId} />}
      {state.syncReview && (
        <QuestionnaireSyncDialog
          review={state.syncReview}
          onCancel={cancelSync}
          onConfirm={confirmSync}
          disabled={!state.lockActive || isBusy}
        />
      )}

      {!isFinal && state.question && (
        <section className="autodoc-form-panel autodoc-form-card" aria-labelledby="interview-question">
          <div className="autodoc-panel-content">
            <h2 id="interview-question" tabIndex={-1} className="bux-h1">{questionText}</h2>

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
                      disabled={isBusy || !state.lockActive}
                    />
                  );
                })}

                <div className="autodoc-form-actions">
                  <button
                    className="bux-button"
                    type="submit"
                    disabled={!state.lockActive}
                    aria-disabled={isBusy || !state.lockActive}
                  >
                    {state.submitting ? "Continuing..." : "Continue"}
                  </button>
                </div>
              </form>
            ) : (
              <RawQuestion question={state.question} />
            )}
          </div>
        </section>
      )}
    </div>
  );
}

export default FormPage;
