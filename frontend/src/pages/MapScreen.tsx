import { useEffect, useState } from "react";

import { getMapJob, requestMap, type CareerMap, type MapStep } from "../api/client";
import { materialLabel, withSkill, type Profile } from "../lib/mapProgress";
import { initialStep, progress, STATUS_LABEL, stepAriaLabel } from "../lib/mapView";
import { stepsLeftLabel } from "../lib/plural";
import { pollJob } from "../lib/poll";

// Экран карты. Неделя 4: карта по навыкам студента строится в очереди, мы ждём её, спрашивая
// статус раз в 2 секунды. «Я уже это умею» добавляет навык и пересобирает карту (ФП-2).
// Карта — путь из 6–8 шагов по порядку, поэтому рисуем её вертикальной дорожкой, а не графом:
// так она читается на телефоне и экранным диктором (обычный нумерованный список).

type Props = { profile: Profile; onBack: () => void };

async function buildMap(profile: Profile): Promise<CareerMap> {
  const { job_id } = await requestMap(profile.professionId, profile.skills);
  const job = await pollJob(job_id, getMapJob, {
    timeoutMessage: "Карта строится слишком долго. Попробуйте ещё раз через минуту",
  });
  if (job.status === "done") return job.map;
  throw new Error(job.status === "failed" ? job.error : "Не получилось построить карту");
}

export function MapScreen({ profile: initialProfile, onBack }: Props) {
  const [profile, setProfile] = useState(initialProfile);
  const [map, setMap] = useState<CareerMap | null>(null);
  const [building, setBuilding] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false; // студент ушёл с экрана — ответ старой задачи не показываем
    setBuilding(true);
    setError(null);
    buildMap(profile)
      .then((ready) => {
        if (!cancelled) setMap(ready);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(e instanceof Error ? e.message : "Не получилось построить карту");
      })
      .finally(() => {
        if (!cancelled) setBuilding(false);
      });
    return () => {
      cancelled = true;
    };
  }, [profile]);

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← К навыкам
      </button>
      <h1>{map?.profession_title ? `Ваша карта: ${map.profession_title}` : "Ваша карта"}</h1>
      {building && (
        <p className="muted notice" role="status">
          {map ? "Пересобираем карту…" : "Строим карту по вашим навыкам — обычно до 30 секунд…"}
        </p>
      )}
      {error && (
        <div role="alert" className="notice">
          <p className="error">{error}</p>
          <button className="link" type="button" onClick={() => setProfile({ ...profile })}>
            Попробовать ещё раз
          </button>
        </div>
      )}
      {map && (
        <CareerPath
          // новая карта — заново открываем её текущий шаг
          key={map.steps.map((step) => `${step.skill}:${step.status}`).join("|")}
          map={map}
          busy={building}
          onMastered={(skill) => setProfile(withSkill(profile, skill))}
        />
      )}
    </main>
  );
}

type PathProps = { map: CareerMap; busy?: boolean; onMastered?: (skill: string) => void };

export function CareerPath({ map, busy = false, onMastered }: PathProps) {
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
            busy={busy}
            onMastered={onMastered}
          />
        ))}
      </ol>
    </section>
  );
}

type StepProps = {
  step: MapStep;
  total: number;
  open: boolean;
  onToggle: () => void;
  busy: boolean;
  onMastered?: (skill: string) => void;
};

function PathStep({ step, total, open, onToggle, busy, onMastered }: StepProps) {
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
            <p className="muted">Подробного пояснения сейчас нет — нейросеть не ответила. Причины выше достаточно, чтобы начать.</p>
          )}
          <h3>Материалы</h3>
          {step.materials && step.materials.length > 0 ? (
            <ul className="materials">
              {step.materials.map((m) => (
                <li key={m.url}>
                  <a href={m.url} target="_blank" rel="noreferrer">
                    {m.title}
                  </a>{" "}
                  <span className={`badge badge--${m.kind}`}>{materialLabel(m)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">Материалы к этому шагу пока подбираем.</p>
          )}
          {onMastered && step.status !== "done" && (
            <button className="btn btn--small" type="button" disabled={busy} onClick={() => onMastered(step.skill)}>
              Я уже это умею
            </button>
          )}
        </div>
      )}
    </li>
  );
}
