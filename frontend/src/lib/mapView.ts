// Что показываем про карту: прогресс и подписи для экранного диктора.
// Отдельно от экрана, чтобы проверить тестами без браузера.

import type { MapStep, StepStatus } from "../api/client";

export type Progress = { done: number; total: number; percent: number };

export function progress(steps: MapStep[]): Progress {
  const total = steps.length;
  const done = steps.filter((s) => s.status === "done").length;
  // округляем вниз: 99% честнее, чем 100%, пока последний шаг не закрыт
  const percent = total === 0 ? 0 : Math.floor((done / total) * 100);
  return { done, total, percent };
}

export const STATUS_LABEL: Record<StepStatus, string> = {
  done: "Пройдено",
  current: "Сейчас",
  todo: "Дальше",
};

export function stepAriaLabel(step: MapStep, total: number): string {
  return `Шаг ${step.order} из ${total}: ${step.title} — ${STATUS_LABEL[step.status].toLowerCase()}`;
}

// Какой шаг открыть сразу: текущий, а если всё пройдено — последний
export function initialStep(steps: MapStep[]): string | null {
  const current = steps.find((s) => s.status === "current");
  return current?.skill ?? steps[steps.length - 1]?.skill ?? null;
}
