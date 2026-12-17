// «Я уже это умею» на шаге карты: навык добавляется к профилю, и карта пересобирается (ФП-2).

import type { Material } from "../api/client";

export type Profile = { professionId: string; skills: string[] };

export function withSkill(profile: Profile, skill: string): Profile {
  if (profile.skills.includes(skill)) return profile;
  return { ...profile, skills: [...profile.skills, skill] };
}

const KIND_LABEL: Record<Material["kind"], string> = {
  free: "бесплатно",
  paid: "платно",
  partner: "партнёр, реклама",
};

export function materialLabel(material: Material): string {
  return KIND_LABEL[material.kind] ?? "";
}
