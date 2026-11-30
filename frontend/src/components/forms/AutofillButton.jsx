export default function AutofillButton({ label, onAutofill, disabled = false }) {
  function handleAutofill(event) {
    const container = event.currentTarget.closest(".bux-form-element");
    onAutofill();

    requestAnimationFrame(() => {
      const control = container?.querySelector("input:checked") || container?.querySelector("input, select, textarea");
      control?.focus();
    });
  }

  return (
    <button
      aria-label={`Autofill ${label}`}
      className="autodoc-autofill-button bux-button bux-button--small"
      disabled={disabled}
      onClick={handleAutofill}
      type="button"
    >
      Autofill
    </button>
  );
}
