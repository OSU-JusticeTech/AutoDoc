import { useEffect, useRef } from "react";
import FinalQuestion from "../components/forms/FinalQuestion";
import QuestionDisplay from "../components/forms/QuestionDisplay";
import QuestionnaireSyncDialog from "../components/forms/QuestionnaireSyncDialog";
import StatusAlert from "../components/forms/StatusAlert";
import useFormInterview from "../hooks/useFormInterview";

function getSaveStateMessage(state, hasUnsavedChanges) {
  if (state.saving) return "Saving progress...";
  if (state.resetting) return "Resetting document...";
  if (!state.savedSession && state.question) return "Progress has not been saved yet.";
  if (hasUnsavedChanges) {
    return state.saveMessage
      ? "Your earlier progress has been saved. You have unsaved changes."
      : "You have unsaved changes.";
  }
  return state.saveMessage;
}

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

  const isFinal = Boolean(state.question && state.question.final);
  const isBusy = state.saving || state.submitting || state.resetting || state.syncing;
  const cannotSave = !state.question || !state.lockActive || state.hasUnmappedFields;
  const canSync = state.question && state.lockActive && !isBusy;
  const saveStateMessage = getSaveStateMessage(state, hasUnsavedChanges);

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

  useEffect(() => {
    onUnsavedChanges(hasUnsavedChanges);
  }, [hasUnsavedChanges, onUnsavedChanges]);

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
        <QuestionDisplay
          state={state}
          isBusy={isBusy}
          submitAnswer={submitAnswer}
          updateValue={updateValue}
          profileAnswers={profileAnswers}
          showValidation={showValidation}
        />
      )}
    </div>
  );
}

export default FormPage;
