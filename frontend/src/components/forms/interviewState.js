import { effectiveFieldValue, fieldValuesMatch, getAutofillValue } from "./formValues";
import { applyInitialValues, getQuestionFields, questionVariables } from "./interviewFields";

export function createInitialState() {
  return {
    question: null,
    fields: [],
    values: {},
    savedValues: {},
    documentId: null,
    lockActive: false,
    lockError: "",
    savedSession: false,
    submitting: false,
    saving: false,
    resetting: false,
    syncing: false,
    error: "",
    saveError: "",
    saveMessage: "",
    syncMessage: "",
    syncReview: null,
    hasUnmappedFields: false,
  };
}

function getReturnedValues(response) {
  return response.values && typeof response.values === "object" ? response.values : {};
}

export function loadInterviewState(response, extraState = {}) {
  const questionFields = getQuestionFields(response.question);
  const returnedValues = getReturnedValues(response);
  const values = applyInitialValues(questionFields.fields, { ...returnedValues, ...extraState.draftValues });
  const savedValues = response.saved_session ? applyInitialValues(questionFields.fields, returnedValues) : {};

  return {
    ...createInitialState(),
    ...extraState,
    ...questionFields,
    values,
    savedValues,
    interviewToken: response.interview_token || null,
    documentId: response.document_id || extraState.documentId || null,
    lockActive: Boolean(response.document_id || extraState.lockActive),
    savedSession: response.saved_session === true,
  };
}

function getValidationMessage(question) {
  const errors = question?.errors;
  if (!errors) return "";
  if (typeof errors === "string") return errors;
  if (Array.isArray(errors)) {
    return errors.filter((message) => typeof message === "string").join(" ");
  }
  return "Some fields need attention and contain errors.";
}

export function applyAnswerResponse(current, response, nextQuestion, variables, submittedValues) {
  const returnedValues = getReturnedValues(response);
  const currentValues = { ...current.values };
  const savedValues = response.saved_session
    ? { ...current.savedValues, ...variables }
    : current.savedValues;

  for (const variable in returnedValues) {
    if (currentValues[variable] !== submittedValues[variable]) continue;

    currentValues[variable] = returnedValues[variable];
    if (response.saved_session) savedValues[variable] = returnedValues[variable];
  }

  const values = applyInitialValues(nextQuestion.fields, currentValues);
  if (response.saved_session) {
    const nextVariables = questionVariables(nextQuestion.fields, values);
    for (const variable in nextVariables) {
      if (!Object.prototype.hasOwnProperty.call(savedValues, variable)) {
        savedValues[variable] = nextVariables[variable];
      }
    }
  }

  return {
    ...current,
    ...nextQuestion,
    values,
    savedValues,
    interviewToken: response.interview_token || current.interviewToken,
    savedSession: response.saved_session === true,
    submitting: false,
    error: getValidationMessage(nextQuestion.question),
    saveError: "",
    saveMessage: "",
  };
}

export function hasUnsavedAnswers(state) {
  if (!state.question) return false;
  if (!state.savedSession) return true;

  const current = questionVariables(state.fields, state.values);
  const saved = questionVariables(state.fields, state.savedValues);
  return JSON.stringify(current) !== JSON.stringify(saved);
}

export function prepareSyncReview(current, profileAnswers, interviewToken) {
  if (!current.lockActive || current.interviewToken !== interviewToken) {
    return { ...current, syncing: false };
  }

  const changes = [];
  let section = "";
  for (const field of current.fields) {
    if (field.note) {
      section = field.note;
      continue;
    }
    if (!field.variable) continue;

    const profileValue = getAutofillValue(field, profileAnswers[field.variable]);
    const formValue = effectiveFieldValue(field, current.values[field.variable]);
    if (profileValue !== undefined && !fieldValuesMatch(field, formValue, profileValue)) {
      changes.push({ field, section, formValue, profileValue });
    }
  }

  return {
    ...current,
    syncing: false,
    syncReview: changes.length ? { changes, interviewToken } : null,
    syncMessage: changes.length ? "" : "No different questionnaire answers apply to this page.",
  };
}

function isReviewCurrent(review, current) {
  if (!current.lockActive || review.interviewToken !== current.interviewToken) return false;
  return review.changes.every(({ field, formValue }) =>
    fieldValuesMatch(field, current.values[field.variable], formValue)
  );
}

export function applySyncSelections(current, selections) {
  const review = current.syncReview;
  if (!review) return current;
  if (!isReviewCurrent(review, current)) {
    return { ...current, syncReview: null, syncMessage: "The form changed. Please sync again." };
  }

  const values = { ...current.values };
  let changed = false;
  for (const { field, profileValue } of review.changes) {
    if (selections[field.variable]) {
      values[field.variable] = profileValue;
      changed = true;
    }
  }

  return {
    ...current,
    values,
    syncReview: null,
    syncMessage: changed
      ? "Selected questionnaire answers applied. Save your progress to keep them."
      : "Original form answers kept.",
  };
}
