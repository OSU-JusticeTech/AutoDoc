import { useEffect, useRef, useState } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'

import AuthProvider from './components/auth/AuthProvider'
import SessionRenewalNotice from './components/auth/SessionRenewalNotice'
import SiteHeader from './components/layout/SiteHeader'
import ReviewDisclaimer from './components/projects/ReviewDisclaimer'
import useAuth from './hooks/useAuth'

import ChangePasswordPage from './pages/ChangePasswordPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import ProjectFormPage from './pages/ProjectFormPage'
import ProjectListPage from './pages/ProjectListPage'
import ProjectPage from './pages/ProjectPage'
import ProjectQuestionnairePage from './pages/ProjectQuestionnairePage'

function AccountLoading() {
  const [showMessage, setShowMessage] = useState(false)

  useEffect(() => {
    const timeout = window.setTimeout(() => setShowMessage(true), 300)
    return () => window.clearTimeout(timeout)
  }, [])

  return (
    <main id="main-content" className="autodoc-main bux-container">
      {showMessage && <p role="status">Loading your account...</p>}
    </main>
  )
}

function AppContent() {
  const location = useLocation()
  const { user, isLoading, error, retry, signOut } = useAuth()
  const [acceptedUserId, setAcceptedUserId] = useState(null)

  useEffect(() => {
    if (!user) setAcceptedUserId(null)
  }, [user])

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

  const readyForProjects = user && !user.must_reset_password
  const isAuthPage = location.pathname === '/login' || location.pathname === '/change-password'

  if (readyForProjects && isAuthPage) {
    return <Navigate to="/" replace />
  }

  if (readyForProjects && acceptedUserId !== user.id) {
    return (
      <main id="main-content" className="autodoc-main bux-container">
        <SessionRenewalNotice />
        <ReviewDisclaimer />
        <button className="bux-button bux-button--primary" type="button" onClick={() => setAcceptedUserId(user.id)}>
          I accept
        </button>
      </main>
    )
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
  const { pathname, hash } = useLocation()
  const previousPath = useRef(pathname)

  useEffect(() => {
    if (previousPath.current !== pathname && !hash) {
      const main = document.getElementById('main-content')
      if (main) {
        main.tabIndex = -1
        main.focus()
      }
    }
    previousPath.current = pathname
  }, [pathname, hash])

  return (
    <div className="autodoc-app">
      <SiteHeader />
      <AppContent />
    </div>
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
