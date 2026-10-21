export function RequiredMarker({ className }) {
  return <span className={className}> (required)</span>;
}

export function FieldError({ id, className }) {
  return (
    <span className={className} id={id}>
      <span className="visually-hidden" data-chrome-nvda-support>
        error
      </span>
      Required
    </span>
  );
}
