// Логика опроса без экрана: что происходит при нажатии на вариант и что уходит на сервер.

import type { SurveyAnswers, SurveyQuestion } from "../api/client";

export type Selection = Record<string, string[]>; // id вопроса → выбранные варианты

export function toggle(question: SurveyQuestion, selected: string[], optionId: string): string[] {
  if (question.kind === "single") return [optionId];
  const option = question.options.find((o) => o.id === optionId);
  if (!option) return selected;
  // «Ничего из этого» снимает остальные варианты, а любой другой вариант снимает «Ничего из этого»
  if (option.exclusive) return selected.includes(optionId) ? [] : [optionId];
  const exclusive = new Set(question.options.filter((o) => o.exclusive).map((o) => o.id));
  const rest = selected.filter((id) => !exclusive.has(id));
  return rest.includes(optionId) ? rest.filter((id) => id !== optionId) : [...rest, optionId];
}

export function isAnswered(selected: string[] | undefined): boolean {
  return (selected?.length ?? 0) > 0;
}

export function toRequest(questions: SurveyQuestion[], selection: Selection): SurveyAnswers {
  return { answers: questions.map((q) => ({ question_id: q.id, option_ids: selection[q.id] ?? [] })) };
}
