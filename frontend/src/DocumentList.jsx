import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from './api'

function DocumentList() {
  const [documents, setDocuments] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api
      .get('/api/needed-documents')
      .then((res) => setDocuments(res.data))
      .catch(() => setError('Could not load documents.'))
  }, [])

  return (
    <div className="flex flex-1 items-center justify-center p-4">
      <div className="w-full max-w-xl">
        <h2 className="mb-4 text-xl font-semibold text-gray-900">Select a document to complete</h2>
        {error && <p className="text-red-700">{error}</p>}
        {!error && !documents && <p className="text-gray-500">Loading…</p>}
        {documents?.length === 0 && <p className="text-gray-500">No documents yet.</p>}
        <ul className="space-y-4">
          {documents?.map((document) => (
            <li key={document.id}>
              <Link
                to={`/documents/${document.id}`}
                className="block rounded border border-gray-300 bg-white p-4 hover:border-red-700"
              >
                <h2 className="text-lg font-semibold text-gray-900">{document.template_name}</h2>
                <p className="text-sm text-gray-500">Status: {document.status}</p>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default DocumentList
