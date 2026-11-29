import { useId, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import useAuth from '../../hooks/useAuth'
import api from '../../api'

export default function ProjectAccess({ project, onUpdated, onUnavailable }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canManage = user.is_admin || user.id === project.owner_id
  const path = `/api/projects/${project.id}`
  const usernameId = useId()
  const [username, setUsername] = useState('')
  const [pending, setPending] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const isPending = Boolean(pending)

  async function change(action, request, success, fallback) {
    setPending(action)
    setError('')
    setMessage('')
    try {
      success(await request())
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      const reason = typeof detail === 'string' ? detail : fallback
      if ([410, 503].includes(requestError.response?.status)) {
        onUnavailable(reason)
      } else {
        setError(reason)
      }
    } finally {
      setPending('')
    }
  }

  function invite(event) {
    event.preventDefault()
    const name = username.trim()
    if (!name) {
      setError('Enter a username.')
      return
    }
    change(
      'invite',
      () => api.post(`${path}/members`, { username: name }),
      (response) => {
        onUpdated(response.data)
        setMessage(`${name} now has access to this project.`)
        setUsername('')
      },
      'We could not invite this user. Please try again.',
    )
  }

  function remove(member) {
    const name = member.username || member.name
    const confirmation = `Remove ${name} from "${project.name}"?`
    if (!window.confirm(confirmation)) return

    change(
      member.id,
      () => api.delete(`${path}/members/${member.id}`),
      (response) => {
        onUpdated(response.data)
      },
      'We could not remove this member. Please try again.',
    )
  }

  function deactivate() {
    const confirmation = `Deactivate "${project.name}"? Only the name and member list will remain.`
    if (!window.confirm(confirmation)) return

    change(
      'deactivate',
      () => api.post(`${path}/deactivate`),
      (response) => {
        onUpdated(response.data)
        setMessage('Project deactivated.')
      },
      'We could not deactivate this project. Please try again.',
    )
  }

  function deleteProject() {
    const confirmation = `Permanently delete "${project.name}" and all its data?`
    if (!window.confirm(confirmation)) return

    change(
      'delete',
      () => api.delete(path),
      () => navigate('/', { replace: true }),
      'We could not delete this project. Please try again.',
    )
  }

  return (
    <section className="autodoc-project-access" aria-label="Project access">
      <div className="autodoc-project-card">
        <h2 className="bux-h2">Project access</h2>
        {!project.deactivated_at && (
          <form className="bux-form autodoc-create-project" onSubmit={invite}>
            <p>Enter an existing account's username to grant access to this project.</p>
            <div className="bux-form-element">
              <label className="bux-form-element__label" htmlFor={usernameId}>Username</label>
              <input
                id={usernameId}
                className="bux-form-element__control"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                disabled={isPending}
                required
              />
            </div>
            <button className="bux-button bux-button--small" type="submit" disabled={isPending}>
              {pending === 'invite' ? 'Inviting...' : 'Give access'}
            </button>
          </form>
        )}
        {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
        {message && <p role="status">{message}</p>}
        <div className="autodoc-project-members">
          <h3 className="bux-h3">Members</h3>
          <ul>
            {project.members.map((member) => {
              const name = member.username || member.name
              const isOwner = member.id === project.owner_id
              const canRemove = canManage && !isOwner && !member.is_admin
              return (
                <li key={member.id}>
                  <span>
                    {name}
                  </span>
                  {canRemove && (
                    <button
                      type="button"
                      className="bux-button bux-button--small"
                      disabled={isPending}
                      aria-label={`Remove ${name} from project membership`}
                      onClick={() => remove(member)}
                    >
                      {pending === member.id ? 'Removing...' : 'Remove'}
                    </button>
                  )}
                </li>
              )
            })}
          </ul>
        </div>
      </div>
      {canManage && (
        <div className="autodoc-project-card">
          <h2 className="bux-h2">Manage project</h2>
          <div className="autodoc-project-actions">
            {!project.deactivated_at && (
              <button
                className="bux-button bux-button--small"
                type="button"
                disabled={isPending}
                onClick={deactivate}
              >
                {pending === 'deactivate' ? 'Deactivating...' : 'Deactivate project'}
              </button>
            )}
            <button
              className="bux-button bux-button--small"
              type="button"
              disabled={isPending}
              onClick={deleteProject}
            >
              {pending === 'delete' ? 'Deleting...' : 'Delete project'}
            </button>
          </div>
        </div>
      )}
    </section>
  )
}
