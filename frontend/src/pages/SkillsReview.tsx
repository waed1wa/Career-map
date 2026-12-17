import { useEffect, useState, type ChangeEvent } from "react";

import { getCatalogSkills, getProfessions, type CatalogSkill, type Profession } from "../api/client";
import { addable, addItem, selectedIds, toggleItem, type ReviewItem } from "../lib/skillsReview";

// «Проверьте навыки»: программа может ошибиться (риск Р-6), поэтому студент всегда видит список
// и может убрать лишнее или добавить пропущенное. Это include «Проверить навыки» в прецедентах.

export type { Profile } from "../lib/mapProgress";
import type { Profile } from "../lib/mapProgress";

type Props = {
  initial: ReviewItem[];
  professionId?: string; // из опроса; для резюме и списка выбирают здесь
  onBack: () => void;
  onDone: (profile: Profile) => void;
};

export function SkillsReview({ initial, professionId, onBack, onDone }: Props) {
  const [items, setItems] = useState(initial);
  const [catalog, setCatalog] = useState<CatalogSkill[]>([]);
  const [professions, setProfessions] = useState<Profession[]>([]);
  const [profession, setProfession] = useState(professionId ?? "");
  const [toAdd, setToAdd] = useState("");

  useEffect(() => {
    getCatalogSkills()
      .then(setCatalog)
      .catch(() => setCatalog([]));
    getProfessions()
      .then((list) => {
        setProfessions(list);
        setProfession((current) => current || list[0]?.id || "");
      })
      .catch(() => setProfessions([]));
  }, []);

  const canAdd = addable(catalog, items);

  function add() {
    const skill = catalog.find((s) => s.id === toAdd);
    if (skill) setItems(addItem(items, skill));
    setToAdd("");
  }

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← Назад
      </button>
      <h1>Проверьте навыки</h1>
      <p className="lead">Снимите галочку, если навык найден по ошибке, и добавьте то, что пропустили.</p>

      {items.length === 0 && <p className="muted">Пока ни одного навыка — карта начнётся с самого первого шага.</p>}
      <fieldset className="choice">
        <legend className="visually-hidden">Ваши навыки</legend>
        {items.map((item) => (
          <label key={item.id} className={`choice__card${item.checked ? " choice__card--active" : ""}`}>
            <input type="checkbox" checked={item.checked} onChange={() => setItems(toggleItem(items, item.id))} />
            <span className="choice__title">{item.title}</span>
            <span className="muted">{item.note}</span>
          </label>
        ))}
      </fieldset>

      {canAdd.length > 0 && (
        <div className="add-skill">
          <label htmlFor="add-skill">Добавить навык</label>
          <select id="add-skill" value={toAdd} onChange={(e: ChangeEvent<HTMLSelectElement>) => setToAdd(e.target.value)}>
            <option value="">Выберите из списка</option>
            {canAdd.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title}
              </option>
            ))}
          </select>
          <button className="link" type="button" disabled={!toAdd} onClick={add}>
            Добавить
          </button>
        </div>
      )}

      <div className="add-skill">
        <label htmlFor="profession">Кем хотите работать</label>
        <select id="profession" value={profession} onChange={(e: ChangeEvent<HTMLSelectElement>) => setProfession(e.target.value)}>
          {professions.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title}
            </option>
          ))}
        </select>
      </div>

      <button
        className="btn"
        type="button"
        disabled={!profession}
        onClick={() => onDone({ professionId: profession, skills: selectedIds(items) })}
      >
        Построить карту
      </button>
    </main>
  );
}
