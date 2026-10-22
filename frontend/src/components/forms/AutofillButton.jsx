export default function AutofillButton({ label, onAutofill }) {
  return (
    <button
      aria-label={`Autofill ${label}`}
      className="autodoc-autofill-button bux-button"
      onClick={onAutofill}
      type="button"
    >
      Autofill
    </button>
  );
}
