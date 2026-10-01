import { useState } from 'react'
import { Link } from 'react-router-dom'

const LONG_DESCRIPTION = 80

function Description({ description, expanded, onToggle }) {
  if (description.length <= LONG_DESCRIPTION) {
    return (
      <p className="mt-1 text-sm leading-6 text-gray-600">{description}</p>
    )
  }

  const paragraphClass = expanded
    ? "mt-1 block text-sm leading-6 text-gray-600"
    : "mt-1 block truncate text-sm leading-6 text-gray-600"

  return (
    <button
      className="block w-full cursor-pointer text-left"
      onClick={onToggle}
      type="button"
    >
      <span className={paragraphClass}>{description}</span>
      <span className="mt-2 block text-sm font-medium text-red-700">
        {expanded ? "Show less" : "Show more"}
      </span>
    </button>
  )
}

function DocumentList({ documents }) {
  const [descIndex, setDescIndex] = useState(null)

  function expandDesc(index) {
    if (descIndex === index) {
      setDescIndex(null)
    } else {
      setDescIndex(index)
    }
  }

  return (
    <div className="flex-1 p-4">
      <div className="mx-auto w-full max-w-xl pt-8">
        <h2 className="mb-4 text-xl font-semibold tracking-tight text-gray-950">Select a document to complete</h2>
        <ul className="space-y-4">
          {documents.map((document, index) => (
            <li
              key={document.id + "-" + index}
              className="rounded border border-gray-300 bg-white p-4 hover:border-red-700"
            >
              <h2 className="text-lg font-semibold tracking-tight text-gray-950">
                <Link className="hover:text-red-700" to={`/documents/${document.id}`}>
                  {document.name}
                </Link>
              </h2>
              <Description
                description={document.description}
                expanded={descIndex === index}
                onToggle={() => expandDesc(index)}
              />
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default DocumentList
