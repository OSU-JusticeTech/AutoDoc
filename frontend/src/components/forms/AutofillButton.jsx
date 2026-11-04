export default function AutofillButton({ label, onAutofill, disabled = false }) {
  return (
    <button
      aria-label={`Autofill ${label}`}
      className="autodoc-autofill-button bux-button bux-button--small"
      disabled={disabled}
      onClick={onAutofill}
      type="button"
    >
      Autofill
    </button>
  );
}
