import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api from './api'

function DocumentPage() {
  const { id } = useParams()
  const [document, setDocument] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    setDocument(null)
    setError(null)
    api
      .get(`/api/needed-documents/${id}`)
      .then((res) => setDocument(res.data))
      .catch((err) => setError(err.response?.status === 404 ? 'Not found' : 'Could not load document.'))
  }, [id])

  return (
    <div className="p-4">
      <Link to="/" className="text-red-700 underline">
        Back
      </Link>
      {error && <p className="mt-4 text-gray-500">{error}</p>}
      {!error && !document && <p className="mt-4 text-gray-500">Loading…</p>}
      {document && (
        <>
          <h1 className="mt-4 text-2xl font-semibold text-gray-900">{document.template_name}</h1>
          <p className="text-sm text-gray-500">Status: {document.status}</p>
        </>
      )}
    </div>
  )
}

export default DocumentPage
