export default function StatusAlert({ message }) {
  return (
    <div className="bux-alert bux-alert--error" role="alert">
      <div className="bux-alert__icon" aria-hidden="true"></div>
      <div className="bux-alert__message">
        <div className="bux-alert__message-title">Some fields need attention</div>
        <div className="bux-alert__message-text">{message}</div>
      </div>
    </div>
  );
}
