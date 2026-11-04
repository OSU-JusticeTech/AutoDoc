import { useEffect, useState } from 'react'
import useAuth from '../hooks/useAuth'

export default function ChangePasswordPage() {
  const { changePassword } = useAuth()
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    document.title = 'AutoDoc - Change password'
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (password !== confirmation) {
      setError('The passwords do not match.')
      return
    }
    if (new TextEncoder().encode(password).length > 72) {
      setError('The password is too long. Use fewer characters.')
      return
    }
    setIsSubmitting(true)
    try {
      await changePassword(password)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'We could not change your password. Please try again.')
      setIsSubmitting(false)
    }
  }

  return (
    <main id="main-content" className="autodoc-main bux-container">
      <section className="autodoc-auth-card" aria-labelledby="password-heading">
        <h1 className="bux-h1" id="password-heading">Change your password</h1>
        <p>Choose a new password before continuing to your projects.</p>
        <form className="bux-form" onSubmit={handleSubmit}>
          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="new-password">New password</label>
            <input className="bux-form-element__control" id="new-password" name="new-password" type="password" autoComplete="new-password" aria-describedby="password-help" minLength={12} maxLength={72} value={password} onChange={(event) => setPassword(event.target.value)} disabled={isSubmitting} required />
            <p className="autodoc-auth-help" id="password-help">Use at least 12 characters.</p>
          </div>
          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="confirm-password">Confirm password</label>
            <input className="bux-form-element__control" id="confirm-password" name="confirm-password" type="password" autoComplete="new-password" minLength={12} maxLength={72} value={confirmation} onChange={(event) => setConfirmation(event.target.value)} disabled={isSubmitting} required />
          </div>
          {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
          <button className="bux-button bux-button--primary" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Saving password...' : 'Save password'}</button>
        </form>
      </section>
    </main>
  )
}
