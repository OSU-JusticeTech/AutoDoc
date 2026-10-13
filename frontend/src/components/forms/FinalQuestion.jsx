export default function FinalQuestion({ question }) {
  return (
    <div className="autodoc-form-panel autodoc-final-card" role="group" aria-roledescription="Card" aria-label="Form complete">
      <div className="autodoc-panel-content">
        <h2 className="bux-h1">Form complete</h2>
        <div>Your form response was accepted and has been generated.</div>
        {question.downloadUrl && (
          <a className="bux-button bux-button--primary" href={question.downloadUrl} rel="noreferrer" target="_blank">
            Download document
          </a>
        )}
      </div>
    </div>
  );
}
