import { useState } from 'react'
import api from './api'

function App() {
  const [endpoint, setEndpoint] = useState('/api/health')
  const [status, setStatus] = useState('Not checked')

  async function checkBackend() {
    setStatus('checking')

    try {
      const response = await api.get(endpoint)
      setStatus(JSON.stringify(response.data))
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'request failed')
    }
  }
  return (
    <div className="p-4 text-white">
      <input value={endpoint} onChange={(event) => setEndpoint(event.target.value)} />
      <button type="button" onClick={checkBackend}>
        Check backend
      </button>
      <p>{status}</p>
    </div>
  )
}

export default App
