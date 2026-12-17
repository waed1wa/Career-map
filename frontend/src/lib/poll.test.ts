import { describe, expect, it } from "vitest";

import type { ResumeStatus } from "../api/client";
import { pollJob, pollResume } from "./poll";

function server(...answers: ResumeStatus[]) {
  const calls: string[] = [];
  const fetchStatus = async (jobId: string) => {
    calls.push(jobId);
    return answers[Math.min(calls.length - 1, answers.length - 1)];
  };
  return { calls, fetchStatus };
}

const noWait = async () => {};
const done: ResumeStatus = { status: "done", skills: [{ id: "git", title: "Git", matched: "Git", source: "dictionary" }] };

// Граничные значения: готово сразу / после ожидания / ровно на последней попытке / не успели
describe("pollResume", () => {
  it("готово с первого раза", async () => {
    const s = server(done);
    expect(await pollResume("j1", s.fetchStatus, { sleep: noWait })).toEqual(done);
    expect(s.calls.length).toBe(1);
  });
  it("ждём, пока pending", async () => {
    const s = server({ status: "pending" }, { status: "pending" }, done);
    expect(await pollResume("j1", s.fetchStatus, { sleep: noWait })).toEqual(done);
    expect(s.calls.length).toBe(3);
  });
  it("ошибка разбора возвращается сразу", async () => {
    const failed: ResumeStatus = { status: "failed", error: "В файле нет текста" };
    expect(await pollResume("j1", server(failed).fetchStatus, { sleep: noWait })).toEqual(failed);
  });
  it("готово ровно на последней попытке", async () => {
    const s = server({ status: "pending" }, { status: "pending" }, done);
    expect(await pollResume("j1", s.fetchStatus, { sleep: noWait, maxAttempts: 3 })).toEqual(done);
  });
  it("не дождались — понятная ошибка", async () => {
    const s = server({ status: "pending" });
    await expect(pollResume("j1", s.fetchStatus, { sleep: noWait, maxAttempts: 3 })).rejects.toThrow(
      "Разбор занимает слишком долго",
    );
    expect(s.calls.length).toBe(3);
  });
});

describe("pollJob", () => {
  it("свой текст ошибки, если не дождались", async () => {
    const s = server({ status: "pending" });
    await expect(
      pollJob("m1", s.fetchStatus, { sleep: noWait, maxAttempts: 2, timeoutMessage: "Карта строится слишком долго" }),
    ).rejects.toThrow("Карта строится слишком долго");
  });
});
