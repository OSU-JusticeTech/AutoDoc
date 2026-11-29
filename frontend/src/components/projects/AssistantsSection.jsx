import { useEffect, useState } from 'react'
import api from '../../api'
import useAuth from '../../hooks/useAuth'

function accountStatus(account) {
  if (account.is_disabled) return 'Disabled'
  if (account.must_reset_password) return 'Password change required'
  return 'Active'
}

export default function AssistantsSection() {
  const { user } = useAuth()
  const [busy, setBusy] = useState('')
  const [actionError, setActionError] = useState('')
  const [credentials, setCredentials] = useState(null)
  const [accounts, setAccounts] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const otherAccounts = accounts.filter((account) => account.id !== user.id)
  const accountsLoaded = !isLoading && !error

  useEffect(() => {
    const controller = new AbortController()
    api.get('/api/admin/users', { signal: controller.signal })
      .then((response) => {
        if (!controller.signal.aborted) setAccounts(response.data)
      })
      .catch((requestError) => {
        if (!controller.signal.aborted) {
          const detail = requestError.response?.data?.detail
          setError(typeof detail === 'string' ? detail : 'We could not load the accounts. Please refresh to try again.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setIsLoading(false)
      })
    return () => controller.abort()
  }, [])

  async function createAccount() {
    setBusy('create')
    setActionError('')
    setCredentials(null)
    try {
      const response = await api.post('/api/admin/users')
      setCredentials(response.data)
      setAccounts((current) => [...current, {
        id: response.data.id,
        username: response.data.username,
        must_reset_password: true,
        is_disabled: false,
      }])
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setActionError(typeof detail === 'string' ? detail : 'We could not create the account. Please try again.')
    } finally {
      setBusy('')
    }
  }

  async function setDisabled(account) {
    setBusy(account.id)
    setActionError('')
    try {
      const response = await api.patch(`/api/admin/users/${account.id}`, { is_disabled: !account.is_disabled })
      setAccounts((current) => current.map((item) => item.id === account.id ? response.data : item))
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setActionError(typeof detail === 'string' ? detail : 'We could not update the account. Please try again.')
    } finally {
      setBusy('')
    }
  }

  async function resetPassword(account) {
    if (!window.confirm(`Reset ${account.username}'s password and sign them out?`)) return
    setBusy(account.id)
    setActionError('')
    setCredentials(null)
    try {
      const response = await api.post(`/api/admin/users/${account.id}/reset-password`)
      setCredentials(response.data)
      setAccounts((current) => current.map((item) =>
        item.id === account.id ? { ...item, must_reset_password: true } : item
      ))
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setActionError(typeof detail === 'string' ? detail : 'We could not reset the password. Please try again.')
    } finally {
      setBusy('')
    }
  }

  return (
    <section className="autodoc-assistants" aria-labelledby="assistants-heading">
      <div className="autodoc-assistant-heading">
        <h2 className="bux-h2" id="assistants-heading">Assistants</h2>
        <button
          className="bux-button bux-button--small"
          type="button"
          disabled={Boolean(busy) || !accountsLoaded}
          onClick={createAccount}
        >
          {busy === 'create' ? 'Creating...' : 'Create account'}
        </button>
      </div>
      {actionError && <div className="bux-alert bux-alert--error" role="alert">{actionError}</div>}
      {credentials && (
        <div className="autodoc-account-credentials" role="status">
          <p>Share these credentials with the account holder. They must choose a new password when they sign in.</p>
          <p><strong>Username:</strong> <code>{credentials.username}</code></p>
          <p><strong>Temporary password:</strong> <code>{credentials.temporary_password}</code></p>
          <button
            className="bux-button bux-button--small"
            type="button"
            onClick={() => setCredentials(null)}
          >
            Dismiss
          </button>
        </div>
      )}
      {isLoading && <p role="status">Loading accounts...</p>}
      {error && <div className="bux-alert bux-alert--error" role="alert">{error}</div>}
      {accountsLoaded && otherAccounts.length === 0 && <p>No accounts found.</p>}
      {accountsLoaded && otherAccounts.length > 0 && (
        <div
          className="autodoc-assistant-table-scroll"
          role="region"
          aria-labelledby="assistants-heading"
          tabIndex={0}
        >
          <table className="autodoc-assistant-table" aria-labelledby="assistants-heading">
            <thead>
              <tr>
                <th scope="col">Username</th>
                <th scope="col">Status</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {otherAccounts.map((account) => {
                const action = account.is_disabled ? 'Enable' : 'Disable'
                return (
                  <tr key={account.id}>
                    <th scope="row">{account.username || 'No username'}</th>
                    <td>{accountStatus(account)}</td>
                    <td>
                      <div className="autodoc-assistant-actions">
                        <button
                          className="bux-button bux-button--small"
                          type="button"
                          disabled={Boolean(busy)}
                          onClick={() => setDisabled(account)}
                          aria-label={`${action} ${account.username || 'account'}`}
                        >
                          {busy === account.id ? 'Saving...' : action}
                        </button>
                        {account.username && (
                          <button
                            className="bux-button bux-button--small"
                            type="button"
                            disabled={Boolean(busy)}
                            onClick={() => resetPassword(account)}
                            aria-label={`Reset password for ${account.username}`}
                          >
                            Reset password
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
