import { describe, expect, it } from "vitest";

import type { MapStep, StepStatus } from "../api/client";
import { initialStep, progress, stepAriaLabel } from "./mapView";

function steps(...statuses: StepStatus[]): MapStep[] {
  return statuses.map((status, i) => ({ order: i + 1, skill: `s${i + 1}`, title: `Навык ${i + 1}`, status, why: "" }));
}

// Граничные значения (лекция 9): ничего не пройдено / часть / всё / пустая карта
describe("progress", () => {
  it("ничего не пройдено", () => {
    expect(progress(steps("current", "todo", "todo"))).toEqual({ done: 0, total: 3, percent: 0 });
  });
  it("часть пройдена — округляем вниз", () => {
    expect(progress(steps("done", "done", "current"))).toEqual({ done: 2, total: 3, percent: 66 });
  });
  it("последний шаг не закрыт — не 100%", () => {
    const seven = steps("done", "done", "done", "done", "done", "done", "current");
    expect(progress(seven).percent).toBe(85);
  });
  it("всё пройдено — 100%", () => {
    expect(progress(steps("done", "done")).percent).toBe(100);
  });
  it("пустая карта не делит на ноль", () => {
    expect(progress([])).toEqual({ done: 0, total: 0, percent: 0 });
  });
});

describe("stepAriaLabel", () => {
  it("номер, название и статус", () => {
    expect(stepAriaLabel(steps("done", "current")[1], 2)).toBe("Шаг 2 из 2: Навык 2 — сейчас");
  });
});

describe("initialStep", () => {
  it("открываем текущий шаг", () => {
    expect(initialStep(steps("done", "current", "todo"))).toBe("s2");
  });
  it("всё пройдено — последний", () => {
    expect(initialStep(steps("done", "done"))).toBe("s2");
  });
  it("пустая карта", () => {
    expect(initialStep([])).toBeNull();
  });
});
