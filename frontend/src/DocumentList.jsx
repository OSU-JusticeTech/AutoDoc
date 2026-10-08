import { useState } from 'react'
import { Link } from 'react-router-dom'

const LONG_DESCRIPTION = 80

function Description({ description, expanded, onToggle }) {
  if (description.length <= LONG_DESCRIPTION) {
    return <div className="bux-card__body">{description}</div>
  }

  const descriptionClass = expanded
    ? 'bux-card__body'
    : 'bux-card__body autodoc-card-description--collapsed'

  return (
    <>
      <div className={descriptionClass}>{description}</div>
      <button className="bux-button bux-button--alt-small autodoc-card-toggle" onClick={onToggle} type="button">
        {expanded ? 'Show less' : 'Show more'}
      </button>
    </>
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
    <main id="main-content" className="autodoc-main bux-container">
      <h1 className="bux-h1">Select a document to complete</h1>
      <ul className="autodoc-document-list bux-grid bux-grid--row-gap-sp-24">
        {documents.map((document, index) => (
          <li className="bux-grid__cell bux-grid__cell--12" key={document.id + '-' + index}>
            <article
              className="bux-card bux-card--linked-headline autodoc-document-card"
              role="group"
              aria-roledescription="Card"
              aria-label={document.name}
            >
              <div className="bux-card__content">
                <h2 className="bux-heading bux-card__heading">
                  <Link
                    className="bux-text-link bux-text-link__headline bux-card__heading--link"
                    to={`/documents/${document.id}`}
                  >
                    <span className="bux-text-link__text bux-text-link__headline__text">{document.name}</span>
                  </Link>
                </h2>
                <Description
                  description={document.description}
                  expanded={descIndex === index}
                  onToggle={() => expandDesc(index)}
                />
              </div>
            </article>
          </li>
        ))}
      </ul>
    </main>
  )
}

export default DocumentList
