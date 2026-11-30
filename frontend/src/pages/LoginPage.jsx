import { useEffect, useState } from 'react'
import useAuth from '../hooks/useAuth'

export default function LoginPage() {
  const { signIn, notice } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    document.title = 'AutoDoc - Sign in'
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    if (isSubmitting) return

    setIsSubmitting(true)
    setError('')

    try {
      await signIn(username.trim(), password)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'We could not sign you in. Please try again.')
      setIsSubmitting(false)
    }
  }

  return (
    <main id="main-content" className="autodoc-main bux-container">
      <section className="autodoc-auth-card" aria-labelledby="login-heading">
        <h1 className="bux-h1" id="login-heading">Sign in</h1>
        <p>Sign in to manage your projects and incorporation forms.</p>
        {notice && <div className="bux-alert bux-alert--warning" role="alert">{notice}</div>}

        <form className="bux-form" onSubmit={handleSubmit}>
          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="username">Username</label>
            <input
              className="bux-form-element__control"
              id="username"
              name="username"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              readOnly={isSubmitting}
              required
            />
          </div>

          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="password">Password</label>
            <input
              className="bux-form-element__control"
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              readOnly={isSubmitting}
              required
            />
          </div>

          {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
          <button className="bux-button bux-button--primary" type="submit" aria-disabled={isSubmitting}>
            {isSubmitting ? 'Signing in...' : 'Sign in'}
          </button>
          <span role="status" className="visually-hidden">{isSubmitting ? 'Signing in...' : ''}</span>
        </form>
      </section>
    </main>
  )
}
