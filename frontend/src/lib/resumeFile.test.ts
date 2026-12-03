import { describe, expect, it } from "vitest";

import { checkResumeFile, formatSize, MAX_RESUME_BYTES } from "./resumeFile";

const MB = 1024 * 1024;

// Граничные значения размера (лекция 9): 4,99 / 5,00 / 5,01 МБ и ровно граница ±1 байт
describe("размер файла резюме", () => {
  it.each([
    ["4,99 МБ", Math.round(4.99 * MB), true],
    ["ровно 5 МБ", MAX_RESUME_BYTES, true],
    ["5 МБ + 1 байт", MAX_RESUME_BYTES + 1, false],
    ["5,01 МБ", Math.round(5.01 * MB), false],
    ["пустой файл", 0, false],
  ])("%s", (_label, size, ok) => {
    expect(checkResumeFile("resume.pdf", size).ok).toBe(ok);
  });
});

// Классы эквивалентности для формата
describe("формат файла резюме", () => {
  it.each([
    ["resume.pdf", true],
    ["Резюме.DOCX", true],
    ["my.resume.final.pdf", true],
    ["resume.doc", false],
    ["photo.jpg", false],
    ["resume", false],
    [".pdf", false],
  ])("%s", (name, ok) => {
    expect(checkResumeFile(name, MB).ok).toBe(ok);
  });
});

describe("сообщение об ошибке", () => {
  it("называет размер файла и предлагает опрос", () => {
    const result = checkResumeFile("resume.pdf", Math.round(5.01 * MB));
    expect(result).toEqual({
      ok: false,
      reason: "Файл 5,01 МБ — это больше 5 МБ. Сожмите его или ответьте на вопросы",
    });
  });

  it("форматирует размер по-русски", () => {
    expect(formatSize(MAX_RESUME_BYTES)).toBe("5,00 МБ");
  });
});
