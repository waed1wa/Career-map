import { describe, expect, it } from "vitest";

import { materialLabel, withSkill } from "./mapProgress";

describe("withSkill", () => {
  const profile = { professionId: "backend-junior", skills: ["git"] };

  it("добавляет освоенный навык", () => {
    expect(withSkill(profile, "sql").skills).toEqual(["git", "sql"]);
  });
  it("повторное нажатие не дублирует навык", () => {
    expect(withSkill(profile, "git")).toBe(profile);
  });
  it("профессия не меняется", () => {
    expect(withSkill(profile, "sql").professionId).toBe("backend-junior");
  });
});

// Платные и партнёрские материалы помечены — студент знает заранее (неделя 4 плана)
describe("materialLabel", () => {
  it.each([
    ["free", "бесплатно"],
    ["paid", "платно"],
    ["partner", "партнёр, реклама"],
  ] as const)("%s → %s", (kind, label) => {
    expect(materialLabel({ title: "Курс", url: "https://a.ru", kind })).toBe(label);
  });
});
