// Экран «Проверьте навыки»: студент всегда проверяет, что нашла программа (include в прецедентах).

import type { CatalogSkill, FoundSkill, SkillRef } from "../api/client";

export type ReviewItem = { id: string; title: string; checked: boolean; note: string };

export function fromResume(found: FoundSkill[]): ReviewItem[] {
  return found.map((s) => ({
    id: s.id,
    title: s.title,
    checked: true,
    note: s.source === "llm" || !s.matched ? "понято по смыслу резюме" : `в резюме: «${s.matched}»`,
  }));
}

export function fromList(skills: SkillRef[], note: string): ReviewItem[] {
  return skills.map((s) => ({ id: s.id, title: s.title, checked: true, note }));
}

export function toggleItem(items: ReviewItem[], id: string): ReviewItem[] {
  return items.map((i) => (i.id === id ? { ...i, checked: !i.checked } : i));
}

// Навыки из справочника, которых ещё нет в списке, — их можно добавить вручную
export function addable(catalog: CatalogSkill[], items: ReviewItem[]): CatalogSkill[] {
  const present = new Set(items.map((i) => i.id));
  return catalog.filter((s) => !present.has(s.id));
}

export function addItem(items: ReviewItem[], skill: SkillRef): ReviewItem[] {
  if (items.some((i) => i.id === skill.id)) return items;
  return [...items, { id: skill.id, title: skill.title, checked: true, note: "добавили вы" }];
}

export function selectedIds(items: ReviewItem[]): string[] {
  return items.filter((i) => i.checked).map((i) => i.id);
}
