import { useEffect, useState } from "react";

import { getHealth, type Health } from "./api/client";
import { Feedback } from "./Feedback";
import { fromList, fromResume, type ReviewItem } from "./lib/skillsReview";
import { EntryChoice } from "./pages/EntryChoice";
import { Landing } from "./pages/Landing";
import { MapScreen } from "./pages/MapScreen";
import { ResumeUpload } from "./pages/ResumeUpload";
import { SkillsPick } from "./pages/SkillsPick";
import { SkillsReview, type Profile } from "./pages/SkillsReview";
import { SurveyScreen } from "./pages/SurveyScreen";

// Экраны без роутера: лендинг → выбор способа → резюме / опрос / список → «Проверьте навыки» → карта.
// Три пути сходятся на одном экране проверки (прецедент «Заполнить профиль» и include «Проверить навыки»).
type Screen =
  | { name: "landing" }
  | { name: "choice" }
  | { name: "resume"; file: File }
  | { name: "survey" }
  | { name: "pick" }
  | { name: "review"; items: ReviewItem[]; professionId?: string; back: Screen }
  | { name: "map"; profile: Profile; back: Screen };

export function App() {
  const [feedback, setFeedback] = useState(() => window.location.hash === "#feedback");
  useEffect(() => {
    const onHashChange = () => setFeedback(window.location.hash === "#feedback");
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const [health, setHealth] = useState<Health | null>(null);
  const [screen, setScreen] = useState<Screen>({ name: "landing" });

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  if (feedback) return <Feedback />;

  const toChoice = () => setScreen({ name: "choice" });

  return (
    <>
      {screen.name === "landing" && <Landing onStart={toChoice} />}
      {screen.name === "choice" && (
        <EntryChoice
          onBack={() => setScreen({ name: "landing" })}
          onContinue={(method, file) => {
            if (method === "resume" && file) setScreen({ name: "resume", file });
            else if (method === "survey") setScreen({ name: "survey" });
            else setScreen({ name: "pick" });
          }}
        />
      )}
      {screen.name === "resume" && (
        <ResumeUpload
          file={screen.file}
          onBack={toChoice}
          onSurvey={() => setScreen({ name: "survey" })}
          onDone={(skills) => setScreen({ name: "review", items: fromResume(skills), back: screen })}
        />
      )}
      {screen.name === "survey" && (
        <SurveyScreen
          onBack={toChoice}
          onDone={(result) =>
            setScreen({
              name: "review",
              items: fromList(result.skills, "по ответам в опросе"),
              professionId: result.profession.id,
              back: { name: "survey" },
            })
          }
        />
      )}
      {screen.name === "pick" && (
        <SkillsPick
          onBack={toChoice}
          onDone={(skills) => setScreen({ name: "review", items: fromList(skills, "отметили вы"), back: screen })}
        />
      )}
      {screen.name === "review" && (
        <SkillsReview
          initial={screen.items}
          professionId={screen.professionId}
          onBack={() => setScreen(screen.back)}
          onDone={(profile) => setScreen({ name: "map", profile, back: screen })}
        />
      )}
      {screen.name === "map" && <MapScreen profile={screen.profile} onBack={() => setScreen(screen.back)} />}
      <footer className="footer">
        <a href="#feedback">Оставить отзыв</a>{" · "}
        API:{" "}
        {health
          ? `${health.status} · база ${health.database ? "✓" : "✗"} · очередь ${health.redis ? "✓" : "✗"}`
          : "не отвечает"}
      </footer>
    </>
  );
}
