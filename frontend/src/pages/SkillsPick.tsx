import { useEffect, useState } from "react";

import { getCatalogSkills, type CatalogSkill, type SkillRef } from "../api/client";

// Третий способ: студент сам отмечает, что уже умеет. Самый быстрый, если резюме нет.

type Props = { onBack: () => void; onDone: (skills: SkillRef[]) => void };

export function SkillsPick({ onBack, onDone }: Props) {
  const [skills, setSkills] = useState<CatalogSkill[] | null>(null);
  const [checked, setChecked] = useState<string[]>([]);
  const [error, setError] = useState(false);

  useEffect(() => {
    getCatalogSkills()
      .then(setSkills)
      .catch(() => setError(true));
  }, []);

  function flip(id: string) {
    setChecked(checked.includes(id) ? checked.filter((c) => c !== id) : [...checked, id]);
  }

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← Выбрать другой способ
      </button>
      <h1>Что вы уже умеете?</h1>
      <p className="lead">Отметьте то, чем пользовались в учёбе или проектах. Если пока ничего — тоже нормально.</p>
      {error && <p className="error">Не удалось загрузить список навыков. Обновите страницу.</p>}
      {!skills && !error && <p className="muted">Загружаем навыки…</p>}
      {skills && (
        <fieldset className="choice skills-grid">
          <legend className="visually-hidden">Навыки</legend>
          {skills.map((s) => (
            <label key={s.id} className={`choice__card choice__card--short${checked.includes(s.id) ? " choice__card--active" : ""}`}>
              <input type="checkbox" checked={checked.includes(s.id)} onChange={() => flip(s.id)} />
              <span className="choice__title">{s.title}</span>
            </label>
          ))}
        </fieldset>
      )}
      <button
        className="btn"
        type="button"
        disabled={!skills}
        onClick={() => skills && onDone(skills.filter((s) => checked.includes(s.id)))}
      >
        Дальше
      </button>
    </main>
  );
}
