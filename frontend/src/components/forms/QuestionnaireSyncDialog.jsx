import { useEffect, useRef, useState } from "react";
import { displayFieldValue } from "./formValues";

export default function QuestionnaireSyncDialog({ review, onCancel, onConfirm, disabled }) {
  const dialogRef = useRef(null);
  const headingRef = useRef(null);
  const [selections, setSelections] = useState(() =>
    Object.fromEntries(review.changes.map(({ field }) => [field.variable, true]))
  );

  useEffect(() => {
    const dialog = dialogRef.current;
    const previousFocus = document.activeElement;
    dialog.showModal();
    headingRef.current.focus();
    return () => {
      dialog.close();
      if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, []);

  function handleCancel(event) {
    event.preventDefault();
    onCancel();
  }

  function handleSubmit(event) {
    event.preventDefault();
    onConfirm(selections);
  }

  function selectAnswer(variable, useQuestionnaireAnswer) {
    setSelections((current) => ({ ...current, [variable]: useQuestionnaireAnswer }));
  }

  return (
    <dialog
      className="autodoc-sync-dialog"
      ref={dialogRef}
      aria-labelledby="sync-review-heading"
      aria-describedby="sync-review-description"
      onCancel={handleCancel}
    >
      <h2 id="sync-review-heading" ref={headingRef} tabIndex={-1}>Sync from questionnaire</h2>
      <p id="sync-review-description">Choose the answer to keep for each field.</p>
      {disabled && <p role="alert">Can't edit right now. Cancel and try again.</p>}
      <form onSubmit={handleSubmit}>
        {review.changes.map(({ field, section, formValue, profileValue }, index) => (
          <fieldset className="autodoc-sync-choice" key={field.variable} disabled={disabled}>
            <legend>{section ? `${section} - ${field.label}` : field.label}</legend>
            <label>
              <input
                type="radio"
                name={`sync-choice-${index}`}
                checked={selections[field.variable]}
                onChange={() => selectAnswer(field.variable, true)}
              />
              <span>
                <strong>Use questionnaire answer</strong>
                <span className="autodoc-sync-answer">{displayFieldValue(field, profileValue)}</span>
              </span>
            </label>
            <label>
              <input
                type="radio"
                name={`sync-choice-${index}`}
                checked={!selections[field.variable]}
                onChange={() => selectAnswer(field.variable, false)}
              />
              <span>
                <strong>Keep form answer</strong>
                <span className="autodoc-sync-answer">{displayFieldValue(field, formValue)}</span>
              </span>
            </label>
          </fieldset>
        ))}
        <div className="autodoc-sync-actions">
          <button className="bux-button" type="submit" disabled={disabled}>Apply answers</button>
          <button className="bux-button" type="button" onClick={onCancel}>Cancel</button>
        </div>
      </form>
    </dialog>
  );
}
