// Ждём фоновую задачу (разбор резюме, построение карты): спрашиваем статус раз в 2 секунды,
// но не бесконечно.

import type { ResumeStatus } from "../api/client";

export const POLL_INTERVAL_MS = 2000;
export const POLL_MAX_ATTEMPTS = 45; // 90 секунд: с запасом к НФТ «карта за 30 секунд»

export class PollTimeout extends Error {}

type Options = {
  intervalMs?: number;
  maxAttempts?: number;
  sleep?: (ms: number) => Promise<void>;
  timeoutMessage?: string;
};

const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

export async function pollJob<T extends { status: string }>(
  jobId: string,
  fetchStatus: (jobId: string) => Promise<T>,
  {
    intervalMs = POLL_INTERVAL_MS,
    maxAttempts = POLL_MAX_ATTEMPTS,
    sleep = wait,
    timeoutMessage = "Сервер отвечает слишком долго. Попробуйте ещё раз",
  }: Options = {},
): Promise<T> {
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const status = await fetchStatus(jobId);
    if (status.status !== "pending") return status;
    if (attempt < maxAttempts) await sleep(intervalMs);
  }
  throw new PollTimeout(timeoutMessage);
}

export const pollResume = (
  jobId: string,
  fetchStatus: (jobId: string) => Promise<ResumeStatus>,
  options: Options = {},
) =>
  pollJob(jobId, fetchStatus, {
    timeoutMessage: "Разбор занимает слишком долго. Попробуйте ещё раз или ответьте на вопросы",
    ...options,
  });
