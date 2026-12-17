// Тонкий клиент к нашему API. Все запросы идут на /api — дальше их проксирует Vite или nginx.

export type Health = {
  status: "ok" | "degraded";
  database: boolean;
  redis: boolean;
  environment: string;
};

export type StepStatus = "done" | "current" | "todo";

// Материалы только из справочника; платные и партнёрские помечены (неделя 4)
export type Material = { title: string; url: string; kind: "free" | "paid" | "partner" };

export type MapStep = {
  order: number;
  skill: string;
  title: string;
  status: StepStatus;
  why: string;
  explanation?: string | null; // пояснение от LLM, может не прийти (LLM недоступна)
  materials?: Material[];
};

export type CareerMap = {
  profession_id: string;
  profession_title?: string;
  version?: number; // есть, если студент вошёл и карта сохранена
  steps_left: number;
  steps: MapStep[];
};

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`/api${path}`);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return (await response.json()) as T;
}

export const getHealth = () => get<Health>("/health");
export const getDemoMap = () => get<CareerMap>("/career-map/demo");

// ---------- неделя 2: опрос, резюме, справочник ----------

export type SkillRef = { id: string; title: string };
export type CatalogSkill = SkillRef & { why: string };
export type Profession = { id: string; title: string; description: string; skills_count: number };

export type SurveyOption = { id: string; text: string; exclusive: boolean };
export type SurveyQuestion = { id: string; text: string; kind: "single" | "multi"; options: SurveyOption[] };
export type SurveyAnswers = { answers: { question_id: string; option_ids: string[] }[] };
export type SurveyResult = { profession: SkillRef; skills: SkillRef[] };

// source: «dictionary» — навык назван в резюме прямо, «llm» — понят по смыслу
export type FoundSkill = SkillRef & { matched: string; source: "dictionary" | "llm" };
export type ResumeStatus =
  | { status: "pending" }
  | { status: "done"; skills: FoundSkill[] }
  | { status: "failed"; error: string };

// Ошибка с текстом от сервера (detail) — его можно показать студенту как есть
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function send<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init);
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = (body as { detail?: unknown } | null)?.detail;
    const message = typeof detail === "string" ? detail : "Сервер не ответил. Попробуйте ещё раз";
    throw new ApiError(message, response.status);
  }
  return body as T;
}

export const getSurveyQuestions = () => send<SurveyQuestion[]>("/survey/questions");
export const postSurveyResult = (answers: SurveyAnswers) =>
  send<SurveyResult>("/survey/result", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(answers),
  });

export function uploadResume(file: File, consent: boolean) {
  const form = new FormData();
  form.append("file", file);
  form.append("consent", consent ? "true" : "false");
  return send<{ job_id: string }>("/profile/resume", { method: "POST", body: form });
}
export const getResumeStatus = (jobId: string) =>
  send<ResumeStatus>(`/profile/resume/${encodeURIComponent(jobId)}`);

export const getCatalogSkills = () => send<CatalogSkill[]>("/catalog/skills");
export const getProfessions = () => send<Profession[]>("/catalog/professions");

// ---------- неделя 4: карта через очередь ----------

export type MapJobStatus =
  | { status: "pending" }
  | { status: "done"; map: CareerMap }
  | { status: "failed"; error: string };

export const requestMap = (professionId: string, skills: string[]) =>
  send<{ job_id: string }>("/career-map", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profession_id: professionId, skills }),
  });
export const getMapJob = (jobId: string) => send<MapJobStatus>(`/career-map/jobs/${encodeURIComponent(jobId)}`);
