// Проверка файла резюме ещё до отправки на сервер: студент сразу видит, что не так.
// Сервер проверяет то же самое ещё раз — клиенту на слово не верим.

export const MAX_RESUME_BYTES = 5 * 1024 * 1024; // 5 МБ, как в плане тестирования
export const ALLOWED_EXTENSIONS = ["pdf", "docx"];

export type ResumeCheck = { ok: true } | { ok: false; reason: string };

export function checkResumeFile(name: string, sizeBytes: number): ResumeCheck {
  const dot = name.lastIndexOf(".");
  const extension = dot > 0 ? name.slice(dot + 1).toLowerCase() : "";
  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    return { ok: false, reason: "Подойдёт файл PDF или DOCX" };
  }
  if (sizeBytes <= 0) {
    return { ok: false, reason: "Файл пустой — выберите другой" };
  }
  if (sizeBytes > MAX_RESUME_BYTES) {
    return { ok: false, reason: `Файл ${formatSize(sizeBytes)} — это больше 5 МБ. Сожмите его или ответьте на вопросы` };
  }
  return { ok: true };
}

export function formatSize(bytes: number): string {
  const megabytes = bytes / (1024 * 1024);
  return `${megabytes.toFixed(2).replace(".", ",")} МБ`;
}
