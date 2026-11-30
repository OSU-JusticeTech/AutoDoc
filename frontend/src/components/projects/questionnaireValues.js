export function normalizeAnswerValue(answer) {
  if (typeof answer === "string") {
    return answer;
  }

  return Array.isArray(answer) ? JSON.stringify(answer) : "";
}

export function parseMultiselectValue(value) {
  if (typeof value !== "string" || value.trim() === "") {
    return [];
  }

  try {
    const parsed = JSON.parse(value);
    return Array.isArray(parsed) && parsed.every((choice) => typeof choice === "string") ? parsed : [];
  } catch {
    return [];
  }
}

function isQuestionVisible(question, values, conditionAnswers) {
  if (!question.show_when) {
    return true;
  }

  return Object.entries(question.show_when).every(([questionId, expectedValue]) => {
    const answer = Object.hasOwn(values, questionId)
      ? values[questionId]
      : normalizeAnswerValue(conditionAnswers[questionId]);
    return answer === expectedValue || parseMultiselectValue(answer).includes(expectedValue);
  });
}

export function getSubsections(questions, values, conditionAnswers) {
  const subsections = new Map();

  for (const question of questions) {
    if (!isQuestionVisible(question, values, conditionAnswers)) {
      continue;
    }

    const subsection = question.subsection || "Additional information";
    if (!subsections.has(subsection)) {
      subsections.set(subsection, []);
    }
    subsections.get(subsection).push(question);
  }

  return Array.from(subsections, ([name, subsectionQuestions]) => ({
    name,
    questions: subsectionQuestions,
  }));
}

export function addMissingAnswers(currentValues, questions, conditionAnswers) {
  const nextValues = { ...currentValues };
  for (const question of questions) {
    if (!Object.hasOwn(nextValues, question.id)) {
      nextValues[question.id] = normalizeAnswerValue(question.answer);
    }
  }
  if (conditionAnswers) {
    for (const [questionId, answer] of Object.entries(conditionAnswers)) {
      if (!Object.hasOwn(nextValues, questionId)) {
        nextValues[questionId] = normalizeAnswerValue(answer);
      }
    }
  }
  return nextValues;
}

export function getVisibleAnswerUpdates(questions, values, savedValues, conditionAnswers) {
  const updates = {};
  for (const question of questions) {
    const value = values[question.id];
    if (value === savedValues[question.id] || !isQuestionVisible(question, values, conditionAnswers)) {
      continue;
    }

    if (question.question_type === "multiselect") {
      const choices = parseMultiselectValue(value);
      updates[question.id] = choices.length > 0 ? choices : null;
    } else {
      updates[question.id] = typeof value === "string" && value.trim() === "" ? null : value;
    }
  }
  return updates;
}
