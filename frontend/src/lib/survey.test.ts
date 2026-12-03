import { describe, expect, it } from "vitest";

import type { SurveyQuestion } from "../api/client";
import { isAnswered, toggle, toRequest } from "./survey";

const goal: SurveyQuestion = {
  id: "goal",
  text: "Кем вы хотите работать?",
  kind: "single",
  options: [
    { id: "backend", text: "Бэкенд", exclusive: false },
    { id: "frontend", text: "Фронтенд", exclusive: false },
  ],
};

const practice: SurveyQuestion = {
  id: "practice",
  text: "Что вы уже делали?",
  kind: "multi",
  options: [
    { id: "git", text: "Git", exclusive: false },
    { id: "docker", text: "Docker", exclusive: false },
    { id: "none", text: "Ничего из этого", exclusive: true },
  ],
};

// Классы эквивалентности (лекция 9): один ответ / несколько / «Ничего из этого» / неизвестный вариант
describe("toggle", () => {
  it("в вопросе с одним ответом новый выбор заменяет старый", () => {
    expect(toggle(goal, ["backend"], "frontend")).toEqual(["frontend"]);
  });
  it("в вопросе с несколькими ответами варианты копятся", () => {
    expect(toggle(practice, ["git"], "docker")).toEqual(["git", "docker"]);
  });
  it("повторное нажатие снимает вариант", () => {
    expect(toggle(practice, ["git", "docker"], "git")).toEqual(["docker"]);
  });
  it("«Ничего из этого» снимает остальные", () => {
    expect(toggle(practice, ["git", "docker"], "none")).toEqual(["none"]);
  });
  it("любой вариант снимает «Ничего из этого»", () => {
    expect(toggle(practice, ["none"], "git")).toEqual(["git"]);
  });
  it("неизвестный вариант ничего не меняет", () => {
    expect(toggle(practice, ["git"], "kotlin")).toEqual(["git"]);
  });
});

describe("isAnswered", () => {
  it("пустой выбор — не отвечено", () => {
    expect(isAnswered([])).toBe(false);
    expect(isAnswered(undefined)).toBe(false);
  });
  it("хотя бы один вариант — отвечено", () => {
    expect(isAnswered(["none"])).toBe(true);
  });
});

describe("toRequest", () => {
  it("все вопросы по порядку, даже без ответа", () => {
    expect(toRequest([goal, practice], { goal: ["backend"] })).toEqual({
      answers: [
        { question_id: "goal", option_ids: ["backend"] },
        { question_id: "practice", option_ids: [] },
      ],
    });
  });
});
