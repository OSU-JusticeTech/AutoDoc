import { useEffect, useRef, useState } from "react";
import api from "../api";
import { getAutofillValue, effectiveFieldValue, fieldValuesMatch } from "../components/forms/formValues";

const lockClaims = new Map();

function createInitialState() {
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

function valuesMatch(first, second) {
  return JSON.stringify(first) === JSON.stringify(second);
}

function prepareFields(question) {
  if (!question || !Array.isArray(question.fields)) return [];

  const fields = [];
  for (let index = 0; index < question.fields.length; index += 1) {
    const source = question.fields[index];

    let note = "";
    if (source.note) note = source.note;
    else if (source.datatype === "note" && source.label) note = source.label;
    else if (source.datatype === "html" && source.label) note = source.label;

    const variable = typeof source.variable_name === "string" && source.variable_name.trim() !== ""
      ? source.variable_name
      : null;

    let label = source.label;
    if (!label) label = source.text;
    if (!label) label = source.question;
    if (!label) label = variable || "Unnamed field";

    let kind = source.field_type;
    if (!kind) kind = source.datatype;
    if (!kind) kind = source.type;
    if (!kind) kind = source.input_type;
    if (kind) kind = kind.toLowerCase();
    else kind = "";
    const isCheckboxGroup = kind === "checkboxes";

    const choices = [];
    if (Array.isArray(source.choices)) {
      for (const choice of source.choices) {
        if (choice && typeof choice === "object") {
          if (isCheckboxGroup && !choice.variable_name) continue;
          let value = choice.value;
          if (value === undefined) value = choice.key;
          if (value === undefined) value = choice.id;
          if (value === undefined) value = choice.label;
          if (value === undefined) value = choice.name;

          let choiceLabel = choice.label;
          if (choiceLabel === undefined) choiceLabel = choice.name;
          if (choiceLabel === undefined) choiceLabel = choice.text;
          if (choiceLabel === undefined) choiceLabel = value;

          choices.push({ value, label: choiceLabel, selected: Boolean(choice.selected) });
        } else {
          choices.push({ value: choice, label: choice, selected: false });
        }
      }
    } else if (source.choices && typeof source.choices === "object") {
      for (const value in source.choices) {
        choices.push({ value, label: source.choices[value], selected: false });
      }
    }
    const isBooleanChoice = source.inputtype === "yesnoradio";
    if (isBooleanChoice && choices.length === 0) {
      choices.push({ value: true, label: "Yes" }, { value: false, label: "No" });
    }

    let initialValue;
    if (isCheckboxGroup) {
      initialValue = Object.fromEntries(choices.map((choice) => [choice.label, choice.selected]));
    } else if (source.default !== undefined) {
      initialValue = source.default;
    } else {
      for (const choice of choices) {
        if (choice.selected) {
          initialValue = choice.value;
          break;
        }
      }
    }

    fields.push({
      index,
      variable,
      label,
      initialValue,
      choices,
      isCheckboxGroup,
      required: source.required !== false && !(isCheckboxGroup && source.none_of_the_above),
      isDate:
        kind === "date" ||
        (typeof source.datatype === "string" && source.datatype.toLowerCase() === "date"),
      isBooleanChoice,
      isCheckbox: !isBooleanChoice && (
        kind.indexOf("yesno") !== -1 ||
        kind.indexOf("checkbox") !== -1 ||
        kind.indexOf("boolean") !== -1 ||
        kind === "yes/no"
      ),
      isMultiline:
        Boolean(source.multiline) ||
        source.inputtype === "area" ||
        kind.indexOf("textarea") !== -1 ||
        kind.indexOf("multiline") !== -1,
      note,
    });
  }

  return fields;
}

function applyInitialValues(fields, currentValues) {
  const values = { ...currentValues };
  for (const field of fields) {
    if (field.note || !field.variable) {
      continue;
    }
    if (values[field.variable] === undefined && field.initialValue !== undefined) {
      values[field.variable] = field.initialValue;
    }
  }
  return values;
}

function questionVariables(fields, values) {
  const variables = {};
  for (const field of fields) {
    if (field.note || !field.variable) {
      continue;
    }
    let value = values[field.variable];
    if (value === undefined) {
      value = field.isCheckboxGroup ? {} : field.isCheckbox ? false : "";
    }
    if (field.isBooleanChoice && value === "") value = null;
    variables[field.variable] = value;
  }
  return variables;
}

function getErrorMessage(error) {
  let message = "Something went wrong.";
  if (error && error.message) {
    message = error.message;
  }

  if (error && error.response && error.response.data) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") {
      message = detail;
    } else if (detail) {
      message = JSON.stringify(detail);
    }
  }

  return message;
}

function getValidationMessage(question) {
  if (!question || !question.errors) {
    return "";
  }

  if (typeof question.errors === "string") {
    return question.errors;
  }

  if (Array.isArray(question.errors)) {
    return question.errors.filter((message) => typeof message === "string").join(" ");
  }

  return "Some fields need attention and contain errors.";
}

export default function useFormInterview(formId, projectId) {
  const [state, setState] = useState(createInitialState);
  const mountedRef = useRef(false);
  const busyRef = useRef(false);
  const requestRef = useRef(0);
  const lockRef = useRef(null);
  const draftRef = useRef({});
  const recoveryDraftRef = useRef(null);
  const [reloadVersion, setReloadVersion] = useState(0);
  useEffect(() => {
    draftRef.current = state.values;
  }, [state.values]);
  function setQuestion(response, extraState = {}) {
    const question = response.question;
    const fields = prepareFields(question);
    const returnedValues = response.values && typeof response.values === "object"
      ? response.values
      : {};
    const initialValues = applyInitialValues(fields, returnedValues);
    const values = applyInitialValues(fields, { ...returnedValues, ...(extraState.draftValues || {}) });
    return {
      ...createInitialState(),
      ...extraState,
      question,
      fields,
      values,
      savedValues: response.saved_session ? { ...initialValues } : {},
      interviewToken: response.interview_token || null,
      documentId: response.document_id || extraState.documentId || null,
      lockActive: Boolean(response.document_id || extraState.lockActive),
      savedSession: response.saved_session === true,
      hasUnmappedFields: fields.some((field) => !field.note && !field.variable),
    };
  }

  useEffect(() => {
    let cancelled = false;
    mountedRef.current = true;
    const requestId = requestRef.current + 1;
    requestRef.current = requestId;

    async function loadQuestion() {
      try {
        const response = await api.post(`/api/projects/${projectId}/forms/${formId}/interview`);
        const documentId = response.data.document_id;
        if (cancelled || requestRef.current !== requestId) {
          if (documentId && !lockClaims.has(documentId)) {
            api.delete(`/api/projects/${projectId}/documents/${documentId}/lock`, { skipAuthRenewal: true }).catch(() => {});
          }
          return;
        }
        const claim = Symbol();
        lockClaims.set(documentId, claim);
        lockRef.current = { documentId, claim };
        const draftValues = recoveryDraftRef.current;
        recoveryDraftRef.current = null;
        setState(setQuestion(response.data, draftValues ? { draftValues } : {}));
      } catch (error) {
        if (cancelled || requestRef.current !== requestId) return;
        const status = error && error.response && error.response.status;
        setState((current) => ({
          ...current,
          submitting: false,
          lockError: status === 423 ? getErrorMessage(error) : "",
          error: status === 423 ? "" : getErrorMessage(error),
        }));
      }
    }

    loadQuestion();

    return () => {
      cancelled = true;
      mountedRef.current = false;
    };
  }, [formId, projectId, reloadVersion]);

  useEffect(() => {
    if (!state.documentId || !state.lockActive) {
      return undefined;
    }

    const documentId = state.documentId;
    let active = true;
    const claim = lockRef.current && lockRef.current.documentId === documentId
      ? lockRef.current.claim
      : Symbol();
    lockClaims.set(documentId, claim);

    async function refreshLock() {
      if (document.visibilityState !== "visible") return;
      try {
        await api.put(`/api/projects/${projectId}/documents/${documentId}/lock`, undefined, { skipAuthRenewal: true });
      } catch (error) {
        const status = error && error.response && error.response.status;
        if (!active || (status !== 409 && status !== 423)) return;
        lockClaims.delete(documentId);
        lockRef.current = null;
        setState((current) => current.documentId === documentId
          ? {
              ...current,
              lockActive: false,
              lockError: "You no longer hold this document's editing lock. Your unsaved answers are still available.",
            }
          : current);
      }
    }

    const heartbeat = window.setInterval(refreshLock, 10 * 60 * 1000);

    function refreshWhenVisible() {
      if (document.visibilityState === "visible") refreshLock();
    }

    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => {
      active = false;
      window.clearInterval(heartbeat);
      document.removeEventListener("visibilitychange", refreshWhenVisible);
      if (lockRef.current && lockRef.current.documentId === documentId && lockRef.current.claim === claim) {
        lockClaims.delete(documentId);
        lockRef.current = null;
        api.delete(`/api/projects/${projectId}/documents/${documentId}/lock`, { skipAuthRenewal: true }).catch(() => {});
      }
    };
  }, [projectId, state.documentId, state.lockActive]);

  const hasUnsavedChanges = Boolean(state.question) && (!state.savedSession || !valuesMatch(
    questionVariables(state.fields, state.values),
    questionVariables(state.fields, state.savedValues),
  ));
  useEffect(() => {
    if (!hasUnsavedChanges) {
      return undefined;
    }

    function warnBeforeUnload(event) {
      event.preventDefault();
      event.returnValue = "";
    }

    window.addEventListener("beforeunload", warnBeforeUnload);
    return () => window.removeEventListener("beforeunload", warnBeforeUnload);
  }, [hasUnsavedChanges]);

  function updateValue(variable, value) {
    if (!variable || busyRef.current || !state.lockActive) {
      return;
    }

    setState((current) => ({
      ...current,
      values: { ...current.values, [variable]: value },
      saveError: "",
      saveMessage: "",
      syncMessage: "",
    }));
  }

  async function saveProgress() {
    if (busyRef.current || !state.lockActive || state.hasUnmappedFields || !state.interviewToken) {
      if (state.hasUnmappedFields) {
        setState((current) => ({
          ...current,
          saveError: "This question's progress cannot be saved.",
          saveMessage: "",
        }));
      }
      return;
    }

    const variables = questionVariables(state.fields, state.values);
    const interviewToken = state.interviewToken;
    busyRef.current = true;
    setState((current) => ({
      ...current,
      saving: true,
      saveError: "",
      saveMessage: "",
      syncMessage: "",
    }));

    try {
      const response = await api.put(`/api/projects/${projectId}/forms/${formId}/interview`, {
        variables,
        interview_token: interviewToken,
      });
      if (!mountedRef.current) return;

      setState((current) => ({
        ...current,
        savedValues: { ...current.savedValues, ...variables },
        interviewToken: response.data.interview_token || current.interviewToken,
        savedSession: response.data.saved_session === true,
        saving: false,
        saveError: "",
        saveMessage: "Your progress has been saved.",
      }));
    } catch (error) {
      if (!mountedRef.current) return;

      const status = error && error.response && error.response.status;
      setState((current) => ({
        ...current,
        saving: false,
        lockActive: status === 423 ? false : current.lockActive,
        lockError: status === 423
          ? "You no longer hold this document's editing lock. Your unsaved answers are still available."
          : current.lockError,
        saveError: `${getErrorMessage(error)} Your unsaved answers are still available.`,
        saveMessage: "",
      }));
    } finally {
      busyRef.current = false;
    }
  }

  async function submitAnswer(event) {
    event.preventDefault();
    if (busyRef.current || !state.lockActive || !state.interviewToken) {
      return;
    }

    const variables = questionVariables(state.fields, state.values);
    const submittedValues = { ...state.values, ...variables };
    const questionName = state.question && state.question.questionName;
    const eventList = state.question && state.question.event_list;
    const interviewToken = state.interviewToken;
    busyRef.current = true;
    setState((current) => ({
      ...current,
      values: { ...current.values, ...variables },
      submitting: true,
      error: "",
      syncMessage: "",
    }));

    try {
      const response = await api.post(`/api/projects/${projectId}/forms/${formId}/interview/answer`, {
        variables,
        questionName,
        eventList,
        interview_token: interviewToken,
      });
      if (!mountedRef.current) return;

      const question = response.data.question;
      const fields = prepareFields(question);
      const validationMessage = getValidationMessage(question);
      setState((current) => {
        const returnedValues = response.data.values && typeof response.data.values === "object"
          ? response.data.values
          : {};
        const currentValues = { ...current.values };
        const savedValues = response.data.saved_session
          ? { ...current.savedValues, ...variables }
          : current.savedValues;
        for (const variable in returnedValues) {
          if (currentValues[variable] === submittedValues[variable]) {
            currentValues[variable] = returnedValues[variable];
            if (response.data.saved_session) savedValues[variable] = returnedValues[variable];
          }
        }
        const values = applyInitialValues(fields, currentValues);
        if (response.data.saved_session) {
          const nextQuestionValues = questionVariables(fields, values);
          for (const variable in nextQuestionValues) {
            if (!Object.prototype.hasOwnProperty.call(savedValues, variable)) {
              savedValues[variable] = nextQuestionValues[variable];
            }
          }
        }

        return {
          ...current,
          question,
          fields,
          values,
          savedValues,
          interviewToken: response.data.interview_token || current.interviewToken,
          savedSession: response.data.saved_session === true,
          submitting: false,
          error: validationMessage,
          saveError: "",
          saveMessage: "",
          hasUnmappedFields: fields.some((field) => !field.note && !field.variable),
        };
      });
    } catch (error) {
      if (!mountedRef.current) return;

      const status = error && error.response && error.response.status;
      setState((current) => ({
        ...current,
        submitting: false,
        lockActive: status === 423 ? false : current.lockActive,
        lockError: status === 423
          ? "You no longer hold this document's editing lock. Your unsaved answers are still available."
          : current.lockError,
        error: getErrorMessage(error),
      }));
    } finally {
      busyRef.current = false;
    }
  }

  async function resetDocument() {
    if (busyRef.current || !state.lockActive) {
      return;
    }

    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    busyRef.current = true;
    setState((current) => ({
      ...current,
      resetting: true,
      error: "",
    }));

    try {
      const response = await api.delete(`/api/projects/${projectId}/forms/${formId}/interview`);
      if (!mountedRef.current || requestRef.current !== requestId) return;
      setState(setQuestion(response.data, { documentId: state.documentId, lockActive: state.lockActive }));
    } catch (error) {
      if (!mountedRef.current || requestRef.current !== requestId) return;
      const status = error && error.response && error.response.status;
      setState((current) => ({
        ...current,
        resetting: false,
        lockActive: status === 423 ? false : current.lockActive,
        lockError: status === 423
          ? "You no longer hold this document's editing lock. Your unsaved answers are still available."
          : current.lockError,
        error: getErrorMessage(error),
      }));
    } finally {
      busyRef.current = false;
    }
  }

  async function syncFromQuestionnaire(loadProfileAnswers) {
    if (busyRef.current || !state.lockActive) {
      return;
    }

    busyRef.current = true;
    setState((current) => ({
      ...current,
      syncing: true,
      saveError: "",
      syncMessage: "",
    }));

    try {
      const profileAnswers = await loadProfileAnswers();
      if (!mountedRef.current) return;

      setState((current) => {
        if (!current.lockActive || current.interviewToken !== state.interviewToken) return { ...current, syncing: false };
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
          syncReview: changes.length ? { changes, interviewToken: current.interviewToken } : null,
          syncMessage: changes.length ? "" : "No different questionnaire answers apply to this page.",
        };
      });
    } catch (error) {
      if (!mountedRef.current) return;
      setState((current) => ({
        ...current,
        syncing: false,
        saveError: getErrorMessage(error),
      }));
    } finally {
      busyRef.current = false;
    }
  }

  function cancelSync() {
    setState((current) => ({ ...current, syncReview: null }));
  }

  function confirmSync(selections) {
    if (busyRef.current) return;
    setState((current) => {
      const review = current.syncReview;
      if (!review) return current;
      if (!current.lockActive || review.interviewToken !== current.interviewToken ||
        review.changes.some(({ field, formValue }) => !fieldValuesMatch(field, current.values[field.variable], formValue))) {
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
      return { ...current, values, syncReview: null, syncMessage: changed ? "Selected questionnaire answers applied. Save your progress to keep them." : "Original form answers kept." };
    });
  }

  return {
    state,
    updateValue,
    submitAnswer,
    saveProgress,
    resetDocument,
    syncFromQuestionnaire,
    cancelSync,
    confirmSync,
    retryLock: () => {
      recoveryDraftRef.current = { ...draftRef.current };
      setReloadVersion((version) => version + 1);
    },
    hasUnsavedChanges,
    showValidation: Boolean(state.error && state.question && state.question.errors),
  };
}
