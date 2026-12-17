import { useState, type FormEvent } from "react";

type Answer = "yes" | "partial" | "no" | "not_tried";

export function Feedback() {
  const [rating, setRating] = useState(0);
  const [ease, setEase] = useState<Answer | "">("");
  const [useful, setUseful] = useState<Answer | "">("");
  const [kind, setKind] = useState("review");
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !rating || !ease || !useful) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rating, ease, useful, kind, comment }),
      });
      if (!response.ok) throw new Error("Не удалось отправить отзыв. Попробуйте позже.");
      setDone(true);
      try {
        const analytics = window as Window & { ym?: (...args: unknown[]) => void };
        if (localStorage.getItem("analytics_consent") === "yes")
          analytics.ym?.(114996379, "reachGoal", "feedback_sent");
      } catch { /* Analytics must not affect feedback. */ }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка отправки");
    } finally { setBusy(false); }
  }
  return (
    <main className="page">
      <a href="#back">Вернуться</a>
      <h1>Обратная связь</h1>
      <section className="card" style={{ maxWidth: 680, margin: "0 auto" }}>
        {done ? <><h2>Спасибо за отзыв!</h2><p>Ваше мнение поможет улучшить CareerMap.</p><a href="./">На главную</a></> :
          <form className="stack" onSubmit={submit}>
            <p>Оцените работу платформы. Отзыв не привязывается к аккаунту.</p>
            <label>Тип обращения<select value={kind} onChange={e => setKind(e.target.value)}><option value="review">Отзыв или предложение</option><option value="bug">Сообщить об ошибке</option></select></label>
            <fieldset style={{ border: 0, padding: 0 }}><legend>Общая оценка</legend>
              <div role="group" aria-label="Оценка от 1 до 5" style={{ display: "flex", gap: 8 }}>
                {[1,2,3,4,5].map(n => <button key={n} type="button" aria-label={`${n} из 5`} aria-pressed={rating === n} onClick={() => setRating(n)} style={{ border: 0, background: "transparent", fontSize: 32, color: n <= rating ? "#b7791f" : "#777" }}>{n <= rating ? "★" : "☆"}</button>)}
              </div>
            </fieldset>
            <label>Удобно ли пользоваться сайтом?<select required value={ease} onChange={e => setEase(e.target.value as Answer)}><option value="">Выберите ответ</option><option value="yes">Да</option><option value="partial">Частично</option><option value="no">Нет</option></select></label>
            <label>Полезна ли карьерная карта?<select required value={useful} onChange={e => setUseful(e.target.value as Answer)}><option value="">Выберите ответ</option><option value="yes">Да</option><option value="partial">Частично</option><option value="no">Нет</option><option value="not_tried">Ещё не пробовал(а)</option></select></label>
            <label>Что можно улучшить?<textarea rows={4} maxLength={1000} value={comment} onChange={e => setComment(e.target.value)} placeholder="Не указывайте пароли, контакты и данные резюме" /></label>
            {error && <p role="alert" className="error">{error}</p>}
            <button type="submit" className="btn" disabled={busy || !rating || !ease || !useful}>{busy ? "Отправляем…" : "Отправить отзыв"}</button>
          </form>}
      </section>
    </main>
  );
}
