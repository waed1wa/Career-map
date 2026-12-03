import { useState } from "react";

import { getResumeStatus, uploadResume, type FoundSkill } from "../api/client";
import { pollResume } from "../lib/poll";

// Загрузка резюме: файл уже проверен на экране выбора, здесь — согласие и ожидание разбора.
// Сервер отвечает сразу номером задачи, а мы раз в 2 секунды спрашиваем, готово ли.

type Props = {
  file: File;
  onBack: () => void;
  onSurvey: () => void;
  onDone: (skills: FoundSkill[]) => void;
};

export function ResumeUpload({ file, onBack, onSurvey, onDone }: Props) {
  const [consent, setConsent] = useState(false);
  const [state, setState] = useState<"idle" | "working" | "failed">("idle");
  const [error, setError] = useState<string | null>(null);

  async function start() {
    setState("working");
    setError(null);
    try {
      const { job_id } = await uploadResume(file, consent);
      const status = await pollResume(job_id, getResumeStatus);
      if (status.status === "done") {
        onDone(status.skills);
        return;
      }
      setError(status.status === "failed" ? status.error : "Не получилось разобрать резюме");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не получилось разобрать резюме");
    }
    setState("failed");
  }

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← Выбрать другой файл
      </button>
      <h1>Разберём ваше резюме</h1>
      <p className="lead">
        Файл «{file.name}». Найдём в нём навыки — потом вы проверите список и поправите, если нужно.
      </p>

      <label className="consent">
        <input type="checkbox" checked={consent} onChange={() => setConsent(!consent)} disabled={state === "working"} />
        <span>
          Согласен на обработку данных из резюме, чтобы найти навыки. Имя и контакты в нейросеть не передаются, а файл
          удаляется сразу после разбора.
        </span>
      </label>

      {state === "working" && (
        <p className="muted" role="status">
          Разбираем резюме… Обычно это занимает до 30 секунд.
        </p>
      )}
      {error && (
        <div role="alert">
          <p className="error">{error}</p>
          <p>
            <button className="link" type="button" onClick={onSurvey}>
              Ответить на 6 вопросов вместо резюме
            </button>
          </p>
        </div>
      )}

      <button className="btn" type="button" disabled={!consent || state === "working"} onClick={start}>
        {state === "failed" ? "Попробовать ещё раз" : "Разобрать резюме"}
      </button>
    </main>
  );
}
