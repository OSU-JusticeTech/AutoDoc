import { useEffect } from 'react'
import { Link } from 'react-router-dom'

function NotFoundPage() {
  useEffect(() => {
    document.title = 'AutoDoc - Page not found'
  }, [])

  return (
    <main id="main-content" className="autodoc-main bux-container">
      <h1 className="bux-h1">Page not found</h1>
      <p>This page does not exist. Choose a project to find its assigned forms.</p>
      <Link className="bux-text-link" to="/">Back to projects</Link>
    </main>
  )
}

export default NotFoundPage
