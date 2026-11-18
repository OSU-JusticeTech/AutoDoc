import { useEffect, useRef, useState } from "react";
import { displayFieldValue } from "./formValues";

export default function QuestionnaireSyncDialog({ review, onCancel, onConfirm, disabled }) {
  const dialogRef = useRef(null);
  const [selections, setSelections] = useState(() => Object.fromEntries(review.changes.map(({ field }) => [field.variable, true])));

  useEffect(() => {
    const dialog = dialogRef.current;
    const previousFocus = document.activeElement;
    dialog.showModal();
    return () => {
      dialog.close();
      if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, []);

  return (
    <dialog className="autodoc-sync-dialog" ref={dialogRef} aria-labelledby="sync-review-heading" aria-describedby="sync-review-description" onCancel={(event) => { event.preventDefault(); onCancel(); }}>
      <h2 id="sync-review-heading">Sync from questionnaire</h2>
      <p id="sync-review-description">Choose which answer to use for each field on this page.</p>
      {disabled && <p role="alert">Your editing session is unavailable. Cancel and reopen sync after reconnecting.</p>}
      <form onSubmit={(event) => { event.preventDefault(); onConfirm(selections); }}>
        {review.changes.map(({ field, section, formValue, profileValue }, index) => (
          <fieldset className="autodoc-sync-choice" key={field.variable} disabled={disabled}>
            <legend>{section ? `${section} - ${field.label}` : field.label}</legend>
            <label>
              <input type="radio" name={`sync-choice-${index}`} checked={selections[field.variable]} onChange={() => setSelections((current) => ({ ...current, [field.variable]: true }))} />
              <span><strong>Use questionnaire answer</strong><span className="autodoc-sync-answer">{displayFieldValue(field, profileValue)}</span></span>
            </label>
            <label>
              <input type="radio" name={`sync-choice-${index}`} checked={!selections[field.variable]} onChange={() => setSelections((current) => ({ ...current, [field.variable]: false }))} />
              <span><strong>Keep form answer</strong><span className="autodoc-sync-answer">{displayFieldValue(field, formValue)}</span></span>
            </label>
          </fieldset>
        ))}
        <div className="autodoc-sync-actions">
          <button className="bux-button" type="submit" disabled={disabled}>Apply selected answers</button>
          <button className="bux-button" type="button" onClick={onCancel}>Cancel</button>
        </div>
      </form>
    </dialog>
  );
}
