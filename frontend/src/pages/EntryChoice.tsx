import { useState, type ChangeEvent } from "react";

import { checkResumeFile, type ResumeCheck } from "../lib/resumeFile";

// Экран «С чего начнём?» — три способа войти (ФП-3 из CJM: студенты уходили,
// когда сервис сразу требовал резюме). Прецедент «Заполнить профиль» и его три варианта.

export type EntryMethod = "resume" | "survey" | "skills";

const OPTIONS: { id: EntryMethod; title: string; text: string }[] = [
  { id: "resume", title: "Загрузить резюме", text: "PDF или DOCX до 5 МБ. Навыки найдём сами, а вы их проверите." },
  { id: "survey", title: "Ответить на 6 вопросов", text: "Если резюме нет. Займёт около двух минут." },
  { id: "skills", title: "Отметить навыки списком", text: "Если знаете, что уже умеете. Быстрее всего." },
];

type Props = {
  onBack: () => void;
  onContinue: (method: EntryMethod, file?: File) => void;
};

export function EntryChoice({ onBack, onContinue }: Props) {
  const [method, setMethod] = useState<EntryMethod | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [check, setCheck] = useState<ResumeCheck | null>(null);

  function pickFile(event: ChangeEvent<HTMLInputElement>) {
    const picked = event.target.files?.[0] ?? null;
    setFile(picked);
    setCheck(picked ? checkResumeFile(picked.name, picked.size) : null);
  }

  const canContinue = method !== null && (method !== "resume" || check?.ok === true);

  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={onBack}>
        ← Назад к примеру карты
      </button>

      <h1>С чего начнём?</h1>
      <p className="lead">Выберите удобный способ — карта получится при любом.</p>

      <fieldset className="choice">
        <legend className="visually-hidden">Способ рассказать о своих навыках</legend>
        {OPTIONS.map((option) => (
          <label key={option.id} className={`choice__card${method === option.id ? " choice__card--active" : ""}`}>
            <input
              type="radio"
              name="entry-method"
              value={option.id}
              checked={method === option.id}
              onChange={() => setMethod(option.id)}
            />
            <span className="choice__title">{option.title}</span>
            <span className="muted">{option.text}</span>
          </label>
        ))}
      </fieldset>

      {method === "resume" && (
        <div className="upload">
          <label className="upload__label" htmlFor="resume-file">
            Файл резюме
          </label>
          <input id="resume-file" type="file" accept=".pdf,.docx" onChange={pickFile} />
          {check && !check.ok && (
            <p className="error" role="alert">
              {check.reason}
            </p>
          )}
          {check?.ok && file && <p className="success">Файл «{file.name}» подходит</p>}
        </div>
      )}

      <button
        className="btn"
        type="button"
        disabled={!canContinue}
        onClick={() => method && onContinue(method, file ?? undefined)}
      >
        Продолжить
      </button>
    </main>
  );
}
