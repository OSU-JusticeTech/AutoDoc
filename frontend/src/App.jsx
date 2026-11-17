import { useEffect, useRef, useState } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import SiteHeader from './components/layout/SiteHeader'
import ProjectListPage from './pages/ProjectListPage'
import ProjectPage from './pages/ProjectPage'
import ProjectQuestionnairePage from './pages/ProjectQuestionnairePage'
import ProjectFormPage from './pages/ProjectFormPage'
import NotFoundPage from './pages/NotFoundPage'
import AuthProvider from './components/auth/AuthProvider'
import useAuth from './hooks/useAuth'
import LoginPage from './pages/LoginPage'
import ChangePasswordPage from './pages/ChangePasswordPage'

function AccountLoading() {
  const [showMessage, setShowMessage] = useState(false)
  useEffect(() => {
    const timeout = window.setTimeout(() => setShowMessage(true), 300)
    return () => window.clearTimeout(timeout)
  }, [])
  return <main id="main-content" className="autodoc-main bux-container" aria-busy="true">{showMessage && <p role="status">Loading your account...</p>}</main>
}

function SessionRenewalNotice() {
  const { expiresSoon, isRenewing, renewalError, renewSession } = useAuth()

  async function handleRenewal() {
    try {
      await renewSession()
    } catch {
      return undefined
    }
  }

  if (!expiresSoon) return null

  return (
    <aside aria-live="polite" className="autodoc-session-notice" role="status" aria-labelledby="session-renewal-heading">
      <h2 className="bux-h3" id="session-renewal-heading">Your session is expiring soon</h2>
      <p>Save your work and stay signed in to continue.</p>
      <button className="bux-button bux-button--primary" disabled={isRenewing} onClick={handleRenewal} type="button">
        {isRenewing ? 'Staying signed in...' : 'Stay signed in'}
      </button>
      {renewalError && <div className="bux-alert bux-alert--error" role="alert">{renewalError}</div>}
    </aside>
  )
}

function ReauthenticationDialog() {
  const { user, reauthenticationMessage, signIn, signOut } = useAuth()
  const [username, setUsername] = useState(user?.username ?? '')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const dialogRef = useRef(null)
  const previousFocusRef = useRef(null)

  useEffect(() => {
    previousFocusRef.current = document.activeElement
    dialogRef.current?.querySelector('input:not([disabled])')?.focus()
    return () => {
      const previousFocus = previousFocusRef.current
      if (previousFocus instanceof HTMLElement && document.contains(previousFocus)) {
        previousFocus.focus()
      }
    }
  }, [])

  function keepFocus(event) {
    if (event.key !== 'Tab') return

    const controls = Array.from(dialogRef.current?.querySelectorAll('input:not([disabled]), button:not([disabled])') ?? [])
    if (controls.length === 0) return

    const firstControl = controls[0]
    const lastControl = controls[controls.length - 1]
    if (event.shiftKey && document.activeElement === firstControl) {
      event.preventDefault()
      lastControl.focus()
    } else if (!event.shiftKey && document.activeElement === lastControl) {
      event.preventDefault()
      firstControl.focus()
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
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
    <div className="autodoc-session-overlay">
      <section aria-labelledby="reauthentication-heading" aria-modal="true" className="autodoc-auth-card autodoc-session-dialog" onKeyDown={keepFocus} ref={dialogRef} role="dialog">
        <h1 className="bux-h1" id="reauthentication-heading">Sign in to continue</h1>
        <p>{reauthenticationMessage}</p>
        <p>Your work is still open. Sign in as the same account to keep working.</p>
        <form className="bux-form" onSubmit={handleSubmit}>
          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="reauthentication-username">Username</label>
            <input autoComplete="username" className="bux-form-element__control" disabled={isSubmitting} id="reauthentication-username" name="username" onChange={(event) => setUsername(event.target.value)} required value={username} />
          </div>
          <div className="bux-form-element">
            <label className="bux-form-element__label" htmlFor="reauthentication-password">Password</label>
            <input autoComplete="current-password" className="bux-form-element__control" disabled={isSubmitting} id="reauthentication-password" name="password" onChange={(event) => setPassword(event.target.value)} required type="password" value={password} />
          </div>
          {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
          <div className="autodoc-auth-actions">
            <button className="bux-button bux-button--primary" disabled={isSubmitting} type="submit">{isSubmitting ? 'Signing in...' : 'Sign in'}</button>
            <button className="bux-button" disabled={isSubmitting} onClick={() => signOut()} type="button">Sign out</button>
          </div>
        </form>
      </section>
    </div>
  )
}

function AppContent() {
  const location = useLocation()
  const { user, isLoading, error, retry, signOut } = useAuth()

  if (isLoading && !user) {
    return <AccountLoading />
  }
  if (error && !user) {
    return (
      <main id="main-content" className="autodoc-main bux-container">
        <div className="bux-alert bux-alert--error" role="alert">{error}</div>
        <div className="autodoc-auth-actions">
          <button className="bux-button" onClick={retry}>Try again</button>
          <button className="bux-button" onClick={() => signOut()}>Back to sign in</button>
        </div>
      </main>
    )
  }
  if (!user && location.pathname !== '/login') {
    return <Navigate to="/login" replace />
  }
  if (user?.must_reset_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }
  if (user && !user.must_reset_password && ['/login', '/change-password'].includes(location.pathname)) {
    return <Navigate to="/" replace />
  }

  return (
    <>
      {user && <SessionRenewalNotice />}
      <Routes key={location.pathname}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/change-password" element={<ChangePasswordPage />} />
        <Route path="/" element={<ProjectListPage />} />
        <Route path="/projects/:projectId" element={<ProjectPage />} />
        <Route path="/projects/:projectId/questionnaire" element={<ProjectQuestionnairePage />} />
        <Route path="/projects/:projectId/forms/:formId" element={<ProjectFormPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  )
}

function ApplicationShell() {
  const { requiresReauthentication, user } = useAuth()

  return (
    <>
      <div aria-hidden={requiresReauthentication ? 'true' : undefined} className="autodoc-app" inert={requiresReauthentication}>
        <SiteHeader />
        <AppContent />
      </div>
      {requiresReauthentication && user && <ReauthenticationDialog />}
    </>
  )
}

function App() {
  return (
    <AuthProvider>
      <ApplicationShell />
    </AuthProvider>
  )
}

export default App
