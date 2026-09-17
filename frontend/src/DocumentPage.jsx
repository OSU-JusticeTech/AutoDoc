import { Link, useParams } from 'react-router-dom'

const documents = [
  { id: '1', name: 'Document 1' },
  { id: '2', name: 'Document 2' },
  { id: '3', name: 'Document 3' },
  { id: '4', name: 'Document 4' },
  { id: '5', name: 'Document 5' },
]

function DocumentPage() {
  const { id } = useParams()
  const document = documents.find((document) => document.id === id)

  return (
    <div className="p-4">
      <Link to="/" className="text-red-700 underline">
        Back
      </Link>
      {document ? (
        <h1 className="mt-4 text-2xl font-semibold text-gray-900">{document.name}</h1>
      ) : (
        <p className="mt-4 text-gray-500">Not found</p>
      )}
    </div>
  )
}

export default DocumentPage
