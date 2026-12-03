import { useEffect, useState } from "react";

import { getDemoMap, type CareerMap, type MapStep } from "../api/client";
import { initialStep, progress, STATUS_LABEL, stepAriaLabel } from "../lib/mapView";
import { stepsLeftLabel } from "../lib/plural";

// Экран карты (неделя 3). Пока по демо-данным, на неделе 4 подключим настоящую карту из очереди.
// Карта — это путь из 6–8 шагов по порядку, поэтому рисуем её вертикальной дорожкой, а не графом:
// так она читается на телефоне и экранным диктором (обычный нумерованный список).

type Props = { onBack: () => void };

export function MapScreen({ onBack }: Props) {
  const [map, setMap] = useState<CareerMap | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getDemoMap()
      .then(setMap)
      .catch(() => setError(true));
  }, []);

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← Назад
      </button>
      <h1>Ваша карта</h1>
      <p className="muted notice">Это пример по демо-данным. Карта по вашим навыкам появится на неделе 4.</p>
      {error && <p className="error">Не удалось загрузить карту. Попробуйте обновить страницу.</p>}
      {!map && !error && <p className="muted">Строим карту…</p>}
      {map && <CareerPath map={map} />}
    </main>
  );
}

export function CareerPath({ map }: { map: CareerMap }) {
  const [openSkill, setOpenSkill] = useState<string | null>(() => initialStep(map.steps));
  const { done, total, percent } = progress(map.steps);

  return (
    <section aria-label="Карта шагов">
      <div className="progress">
        <p className="steps-left">{stepsLeftLabel(map.steps_left)}</p>
        <div
          className="progress__bar"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          aria-label={`Пройдено ${done} из ${total}`}
        >
          <span style={{ width: `${percent}%` }} />
        </div>
      </div>

      <ol className="path">
        {map.steps.map((step) => (
          <PathStep
            key={step.skill}
            step={step}
            total={total}
            open={openSkill === step.skill}
            onToggle={() => setOpenSkill(openSkill === step.skill ? null : step.skill)}
          />
        ))}
      </ol>
    </section>
  );
}

function PathStep({ step, total, open, onToggle }: { step: MapStep; total: number; open: boolean; onToggle: () => void }) {
  const cardId = `step-card-${step.skill}`;
  return (
    <li className={`path__step path__step--${step.status}`}>
      <button
        type="button"
        className="path__head"
        aria-expanded={open}
        aria-controls={cardId}
        aria-label={stepAriaLabel(step, total)}
        onClick={onToggle}
      >
        <span className="path__num" aria-hidden="true">
          {step.status === "done" ? "✓" : step.order}
        </span>
        <span className="path__title">{step.title}</span>
        <span className="path__badge">{STATUS_LABEL[step.status]}</span>
      </button>
      {open && (
        <div className="path__card" id={cardId}>
          <h3>Зачем этот шаг</h3>
          <p>{step.why}</p>
          {step.explanation ? (
            <p className="muted">{step.explanation}</p>
          ) : (
            <p className="muted">Подробное пояснение появится позже — пока хватит причины выше.</p>
          )}
          <h3>Материалы</h3>
          <p className="muted">Курсы и задания к шагу добавим на неделе 4.</p>
        </div>
      )}
    </li>
  );
}
