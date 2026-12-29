export const MAX_TRANSCRIPT_LENGTH = 30_000;

const DEFAULT_API_URL = (import.meta.env?.VITE_API_URL || '').replace(/\/$/, '');

export function validateTranscript(text) {
  if (typeof text !== 'string' || !text.trim()) {
    return 'Введите текст встречи.';
  }
  if (text.trim().length > MAX_TRANSCRIPT_LENGTH) {
    return `Текст не должен превышать ${MAX_TRANSCRIPT_LENGTH.toLocaleString('ru-RU')} символов.`;
  }
  return '';
}

function isValidAnalysis(data) {
  return data &&
    ['ru', 'en', 'other'].includes(data.language) &&
    typeof data.summary === 'string' &&
    Boolean(data.summary.trim()) &&
    Array.isArray(data.summary_evidence) &&
    data.summary_evidence.every((item) => typeof item === 'string') &&
    Array.isArray(data.tasks) &&
    data.tasks.every((task) =>
      task &&
      typeof task.action === 'string' &&
      (task.assignee === null || typeof task.assignee === 'string') &&
      (task.deadline === null || typeof task.deadline === 'string') &&
      typeof task.evidence === 'string'
    );
}

export async function analyzeMeetingTranscript(
  text,
  {
    fetchImpl = globalThis.fetch,
    baseUrl = DEFAULT_API_URL,
    timeoutMs = 95_000,
  } = {},
) {
  const validation = validateTranscript(text);
  if (validation) throw new Error(validation);

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetchImpl(`${baseUrl.replace(/\/$/, '')}/api/meetings/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ text: text.trim() }),
      signal: controller.signal,
    });
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const message = typeof data?.detail === 'string'
        ? data.detail
        : 'Сервер не смог обработать запрос. Попробуйте ещё раз.';
      throw new Error(message);
    }
    if (!isValidAnalysis(data)) {
      throw new Error('Сервер вернул некорректный результат. Попробуйте ещё раз.');
    }
    return data;
  } catch (error) {
    if (error.name === 'AbortError' || controller.signal.aborted) {
      throw new Error('Время ожидания истекло. Попробуйте ещё раз.');
    }
    if (error instanceof TypeError) {
      throw new Error('Не удалось подключиться к серверу. Проверьте соединение.');
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}
