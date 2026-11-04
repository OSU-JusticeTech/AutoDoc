import { useId, useState } from 'react'
import api from '../../api'

export default function ProjectAccess({ project, onUpdated }) {
  const usernameId = useId()
  const [username, setUsername] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function invite(event) {
    event.preventDefault()
    const name = username.trim()
    if (!name) {
      setError('Enter a username.')
      return
    }
    setIsSubmitting(true)
    setError('')
    setMessage('')
    try {
      const response = await api.post(`/api/projects/${project.id}/members`, { username: name })
      onUpdated(response.data)
      setMessage(`${name} now has access to this project.`)
      setUsername('')
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'We could not invite this user. Please try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="autodoc-project-access" aria-label="Project access">
        <div className="autodoc-project-card">
          <h2 className="bux-h2">Project access</h2>
          <p>Enter an existing account's username to grant access to project.</p>
          <form className="bux-form autodoc-create-project" onSubmit={invite}>
            <div className="bux-form-element">
              <label className="bux-form-element__label" htmlFor={usernameId}>Username</label>
              <input id={usernameId} className="bux-form-element__control" value={username} onChange={(event) => setUsername(event.target.value)} disabled={isSubmitting} required />
            </div>
            <button className="bux-button bux-button--small" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Inviting...' : 'Give access'}</button>
          </form>
          {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
          {message && <p role="status">{message}</p>}
          <div className="autodoc-project-members">
            <h3 className="bux-h3">Members</h3>
            <ul>{project.members.map((member) => <li key={member.id}>{member.username || member.name}</li>)}</ul>
          </div>
        </div>
    </section>
  )
}
