import { useEffect, useState } from "react";

import { getSurveyQuestions, postSurveyResult, type SurveyQuestion, type SurveyResult } from "../api/client";
import { isAnswered, toggle, toRequest, type Selection } from "../lib/survey";

// Опрос из 6 вопросов — способ войти без резюме (ФП-3). По одному вопросу на экран:
// так проще на телефоне и видно, сколько осталось.

type Props = { onBack: () => void; onDone: (result: SurveyResult) => void };

export function SurveyScreen({ onBack, onDone }: Props) {
  const [questions, setQuestions] = useState<SurveyQuestion[] | null>(null);
  const [index, setIndex] = useState(0);
  const [selection, setSelection] = useState<Selection>({});
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getSurveyQuestions()
      .then(setQuestions)
      .catch(() => setError("Не удалось загрузить вопросы. Обновите страницу"));
  }, []);

  if (!questions) {
    return (
      <main className="page narrow">
        {error ? <p className="error">{error}</p> : <p className="muted">Загружаем вопросы…</p>}
      </main>
    );
  }

  const question = questions[index];
  const selected = selection[question.id] ?? [];
  const last = index === questions.length - 1;

  async function next() {
    if (!questions) return;
    if (!last) {
      setIndex(index + 1);
      return;
    }
    setSending(true);
    setError(null);
    try {
      onDone(await postSurveyResult(toRequest(questions, selection)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не получилось отправить ответы");
      setSending(false);
    }
  }

  const type = question.kind === "single" ? "radio" : "checkbox";
  return (
    <main className="page narrow">
      <button className="link" type="button" onClick={index === 0 ? onBack : () => setIndex(index - 1)}>
        ← {index === 0 ? "Выбрать другой способ" : "Предыдущий вопрос"}
      </button>
      <p className="steps-left">
        Вопрос {index + 1} из {questions.length}
      </p>
      <fieldset className="choice" key={question.id}>
        <legend>
          <h1 className="question">{question.text}</h1>
          {question.kind === "multi" && <span className="muted">Можно выбрать несколько</span>}
        </legend>
        {question.options.map((option) => {
          const checked = selected.includes(option.id);
          return (
            <label key={option.id} className={`choice__card choice__card--short${checked ? " choice__card--active" : ""}`}>
              <input
                type={type}
                name={question.id}
                value={option.id}
                checked={checked}
                onChange={() => setSelection({ ...selection, [question.id]: toggle(question, selected, option.id) })}
              />
              <span className="choice__title">{option.text}</span>
            </label>
          );
        })}
      </fieldset>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button className="btn" type="button" disabled={!isAnswered(selected) || sending} onClick={next}>
        {last ? (sending ? "Считаем навыки…" : "Готово") : "Дальше"}
      </button>
    </main>
  );
}
