import { Link } from 'react-router-dom'

const documents = [
  { id: '1', name: 'Document 1', description: 'Example description for document one.' },
  { id: '2', name: 'Document 2', description: 'Example description for document two.' },
  { id: '3', name: 'Document 3', description: 'Example description for document three.' },
  { id: '4', name: 'Document 4', description: 'Example description for document four.' },
  { id: '5', name: 'Document 5', description: 'Example description for document five.' },
]

function DocumentList() {
  return (
    <div className="flex flex-1 items-center justify-center p-4">
      <div className="w-full max-w-xl">
        <h2 className="mb-4 text-xl font-semibold text-gray-900">Select a document to complete</h2>
        <ul className="space-y-4">
          {documents.map((document) => (
            <li key={document.id}>
              <Link
                to={`/documents/${document.id}`}
                className="block rounded border border-gray-300 bg-white p-4 hover:border-red-700"
              >
                <h2 className="text-lg font-semibold text-gray-900">{document.name}</h2>
                <p className="text-sm text-gray-500">{document.description}</p>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default DocumentList
