import { useEffect, useRef, useState } from "react";
import api from "../api";
import { getQuestionFields, questionVariables } from "../components/forms/interviewFields";
import {
  applyAnswerResponse,
  applySyncSelections,
  createInitialState,
  hasUnsavedAnswers,
  loadInterviewState,
  prepareSyncReview,
} from "../components/forms/interviewState";

const lockClaims = new Map();

const lostLockMessage = "You no longer hold this document's editing lock. Your unsaved answers are still available.";

function releaseDocumentLock(projectId, documentId) {
  api.delete(`/api/projects/${projectId}/documents/${documentId}/lock`, { skipAuthRenewal: true }).catch(() => {});
}

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (detail) return JSON.stringify(detail);
  return error?.message || "Something went wrong.";
}

export default function useFormInterview(formId, projectId) {
  const [state, setState] = useState(createInitialState);
  const [reloadVersion, setReloadVersion] = useState(0);

  const mountedRef = useRef(false);
  const busyRef = useRef(false);
  const requestRef = useRef(0);
  const lockRef = useRef(null);
  const draftRef = useRef({});
  const recoveryDraftRef = useRef(null);

  useEffect(() => {
    draftRef.current = state.values;
  }, [state.values]);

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
            releaseDocumentLock(projectId, documentId);
          }
          return;
        }

        const claim = Symbol();
        lockClaims.set(documentId, claim);
        lockRef.current = { documentId, claim };

        const draftValues = recoveryDraftRef.current;
        recoveryDraftRef.current = null;
        setState(loadInterviewState(response.data, draftValues ? { draftValues } : {}));
      } catch (error) {
        if (cancelled || requestRef.current !== requestId) return;
        const status = error?.response?.status;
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
        await api.put(`/api/projects/${projectId}/documents/${documentId}/lock`, undefined, {
          skipAuthRenewal: true,
        });
      } catch (error) {
        const status = error?.response?.status;
        if (!active || (status !== 409 && status !== 423)) return;
        lockClaims.delete(documentId);
        lockRef.current = null;
        setState((current) => {
          if (current.documentId !== documentId) return current;
          return { ...current, lockActive: false, lockError: lostLockMessage };
        });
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
      if (lockRef.current?.documentId === documentId && lockRef.current.claim === claim) {
        lockClaims.delete(documentId);
        lockRef.current = null;
        releaseDocumentLock(projectId, documentId);
      }
    };
  }, [projectId, state.documentId, state.lockActive]);

  const hasUnsavedChanges = hasUnsavedAnswers(state);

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

      const lostLock = error?.response?.status === 423;
      setState((current) => ({
        ...current,
        saving: false,
        lockActive: lostLock ? false : current.lockActive,
        lockError: lostLock ? lostLockMessage : current.lockError,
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

      const nextQuestion = getQuestionFields(response.data.question);
      setState((current) => applyAnswerResponse(current, response.data, nextQuestion, variables, submittedValues));
    } catch (error) {
      if (!mountedRef.current) return;

      const lostLock = error?.response?.status === 423;
      setState((current) => ({
        ...current,
        submitting: false,
        lockActive: lostLock ? false : current.lockActive,
        lockError: lostLock ? lostLockMessage : current.lockError,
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
      setState(loadInterviewState(response.data, {
        documentId: state.documentId,
        lockActive: state.lockActive,
      }));
    } catch (error) {
      if (!mountedRef.current || requestRef.current !== requestId) return;
      const lostLock = error?.response?.status === 423;
      setState((current) => ({
        ...current,
        resetting: false,
        lockActive: lostLock ? false : current.lockActive,
        lockError: lostLock ? lostLockMessage : current.lockError,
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

      setState((current) => prepareSyncReview(current, profileAnswers, state.interviewToken));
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
    setState((current) => applySyncSelections(current, selections));
  }

  function retryLock() {
    recoveryDraftRef.current = { ...draftRef.current };
    setReloadVersion((version) => version + 1);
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
    retryLock,
    hasUnsavedChanges,
    showValidation: Boolean(state.error && state.question && state.question.errors),
  };
}
