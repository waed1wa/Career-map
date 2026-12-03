import { useEffect, useState } from "react";

import { getHealth, type Health } from "./api/client";
import { EntryChoice, type EntryMethod } from "./pages/EntryChoice";
import { Landing } from "./pages/Landing";

// Пока три состояния вместо роутера: лендинг → выбор способа входа → следующий шаг.
// Экраны опроса и загрузки резюме подключаются на неделе 2 (план на 45 дней).
type Screen = { name: "landing" } | { name: "choice" } | { name: "next"; method: EntryMethod };

const NEXT_STEP: Record<EntryMethod, string> = {
  resume: "Загрузка резюме",
  survey: "Опрос из 6 вопросов",
  skills: "Список навыков",
};

export function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [screen, setScreen] = useState<Screen>({ name: "landing" });

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  return (
    <>
      {screen.name === "landing" && <Landing onStart={() => setScreen({ name: "choice" })} />}
      {screen.name === "choice" && (
        <EntryChoice
          onBack={() => setScreen({ name: "landing" })}
          onContinue={(method) => setScreen({ name: "next", method })}
        />
      )}
      {screen.name === "next" && (
        <main className="page narrow">
          <h1>{NEXT_STEP[screen.method]}</h1>
          <p className="lead">Этот экран появится на неделе 2.</p>
          <button className="link" type="button" onClick={() => setScreen({ name: "choice" })}>
            ← Выбрать другой способ
          </button>
        </main>
      )}
      <footer className="footer">
        API:{" "}
        {health
          ? `${health.status} · база ${health.database ? "✓" : "✗"} · очередь ${health.redis ? "✓" : "✗"}`
          : "не отвечает"}
      </footer>
    </>
  );
}
