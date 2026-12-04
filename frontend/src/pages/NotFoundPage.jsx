import { useEffect } from 'react'
import BackLink from '../components/layout/BackLink'

function NotFoundPage() {
  useEffect(() => {
    document.title = 'AutoDoc - Page not found'
  }, [])

  return (
    <main id="main-content" className="autodoc-main bux-container">
      <h1 className="bux-h1">Page not found</h1>
      <p>This page does not exist. Choose a project to find its assigned forms.</p>
      <BackLink to="/">Back to projects</BackLink>
    </main>
  )
}

export default NotFoundPage
