import FieldInput from "../components/forms/FieldInput";
import FinalQuestion from "../components/forms/FinalQuestion";
import { RawQuestion, SectionHeading } from "../components/forms/QuestionDisplay";
import StatusAlert from "../components/forms/StatusAlert";
import useFormInterview from "../hooks/useFormInterview";

function FormPage({ formId }) {
  const { state, updateValue, submitAnswer, showValidation } = useFormInterview(formId);
  const fields = state.fields;
  const isFinal = Boolean(state.question && state.question.final);
  let questionText = "Form question";
  if (state.question) {
    questionText =
      state.question.question ||
      state.question.title ||
      state.question.questionText ||
      state.question.questionName ||
      questionText;
  }

  if (!state.question && !state.error) {
    return (
      <div className="autodoc-form-panel autodoc-loading-card" role="status">
        <div>Loading form…</div>
      </div>
    );
  }

  return (
    <div className="autodoc-stack">
      {state.error && <StatusAlert message={state.error} />}

      {isFinal && <FinalQuestion question={state.question} />}

      {!isFinal && state.question && (
        <div
          className="autodoc-form-panel autodoc-form-card"
          role="group"
          aria-roledescription="Card"
          aria-label={questionText}
        >
          <div className="autodoc-panel-content">
            <h2 className="bux-h1">{questionText}</h2>

            {fields.length > 0 ? (
              <form className="autodoc-form" onSubmit={submitAnswer}>
                {fields.map((field) => {
                  if (field.note) {
                    return <SectionHeading key={"note-" + field.index} title={field.note} />;
                  }

                  return (
                    <FieldInput
                      key={field.variable + "-" + field.index}
                      field={field}
                      index={field.index}
                      value={state.values[field.variable]}
                      onChange={updateValue}
                      showValidation={showValidation}
                    />
                  );
                })}

                <div className="autodoc-form-actions">
                  <button
                    className="bux-button"
                    type="submit"
                    disabled={state.submitting || !state.session}
                    aria-disabled={state.submitting || !state.session}
                  >
                    Continue
                  </button>
                </div>
              </form>
            ) : (
              <RawQuestion question={state.question} />
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default FormPage;
