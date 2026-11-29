export function SectionHeading({ title }) {
  if (!title) return null;

  return <h3 className="bux-h2 autodoc-section-heading">{title}</h3>;
}

export function RawQuestion({ question }) {
  return <pre className="autodoc-raw-question">{JSON.stringify(question, null, 2)}</pre>;
}
