import useAuth from '../../hooks/useAuth'

export default function SessionRenewalNotice() {
  const { expiresSoon, isRenewing, renewalError, renewSession } = useAuth()
  if (!expiresSoon) return null

  function handleRenewal() {
    renewSession().catch(() => undefined)
  }

  return (
    <aside
      aria-live="polite"
      aria-labelledby="session-renewal-heading"
      className="autodoc-session-notice"
      role="status"
    >
      <h2 className="bux-h3" id="session-renewal-heading">Your session is expiring soon</h2>
      <p>Save your work and stay signed in to continue.</p>

      <button
        className="bux-button bux-button--primary"
        disabled={isRenewing}
        onClick={handleRenewal}
        type="button"
      >
        {isRenewing ? 'Staying signed in...' : 'Stay signed in'}
      </button>

      {renewalError && <div className="bux-alert bux-alert--error" role="alert">{renewalError}</div>}
    </aside>
  )
}
