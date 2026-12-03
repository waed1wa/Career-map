import { describe, expect, it } from "vitest";

import type { CatalogSkill, FoundSkill } from "../api/client";
import { addable, addItem, fromResume, selectedIds, toggleItem } from "./skillsReview";

const found: FoundSkill[] = [
  { id: "sql", title: "SQL и базы данных", matched: "PostgreSQL", source: "dictionary" },
  { id: "team-project", title: "Первый проект в команде", matched: "", source: "llm" },
];

const catalog: CatalogSkill[] = [
  { id: "git", title: "Git и GitHub", why: "" },
  { id: "sql", title: "SQL и базы данных", why: "" },
];

describe("fromResume", () => {
  it("показываем, откуда взялся навык", () => {
    expect(fromResume(found).map((i) => i.note)).toEqual(["в резюме: «PostgreSQL»", "понято по смыслу резюме"]);
  });
  it("всё найденное сначала отмечено", () => {
    expect(selectedIds(fromResume(found))).toEqual(["sql", "team-project"]);
  });
});

describe("правка списка", () => {
  it("снятый навык не уходит в карту", () => {
    expect(selectedIds(toggleItem(fromResume(found), "team-project"))).toEqual(["sql"]);
  });
  it("добавить можно только то, чего ещё нет", () => {
    expect(addable(catalog, fromResume(found)).map((s) => s.id)).toEqual(["git"]);
  });
  it("добавленный навык отмечен, повтор не дублируется", () => {
    const once = addItem(fromResume(found), catalog[0]);
    expect(addItem(once, catalog[0])).toHaveLength(3);
    expect(selectedIds(once)).toEqual(["sql", "team-project", "git"]);
  });
});
