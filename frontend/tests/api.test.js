import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analyzeMeetingTranscript, validateTranscript } from '../src/api/meetingApi.js';

const result = {
  language: 'ru', summary: 'Команда обсудила релиз.',
  summary_evidence: ['Команда обсудила релиз.'],
  tasks: [],
};

test('blank and whitespace checks do not call fetch', async () => {
  for (const text of ['', '  \n ']) {
    let calls = 0;
    await assert.rejects(analyzeMeetingTranscript(text, {
      fetchImpl: async () => { calls++; },
    }), /Введите текст/);
    assert.equal(calls, 0);
  }
});

test('input length check', () => assert.match(validateTranscript('x'.repeat(30001)), /не должен превышать/));

test('success uses native-fetch compatible request and trims input', async () => {
  const data = await analyzeMeetingTranscript('  Встреча  ', {
    fetchImpl: async (url, options) => {
      assert.equal(url, '/api/meetings/analyze');
      assert.equal(options.method, 'POST');
      assert.deepEqual(JSON.parse(options.body), { text: 'Встреча' });
      return Response.json(result);
    },
  });
  assert.deepEqual(data, result);
});

test('optional API base URL', async () => {
  await analyzeMeetingTranscript('Встреча', {
    baseUrl: 'https://example.test/',
    fetchImpl: async (url) => {
      assert.equal(url, 'https://example.test/api/meetings/analyze');
      return Response.json(result);
    },
  });
});

test('server error keeps useful message', async () => {
  await assert.rejects(analyzeMeetingTranscript('Встреча', {
    fetchImpl: async () => Response.json({ detail: 'Модель недоступна' }, { status: 503 }),
  }), /Модель недоступна/);
});

test('malformed response rejected', async () => {
  await assert.rejects(analyzeMeetingTranscript('Встреча', {
    fetchImpl: async () => Response.json({ summary: 'неполные данные' }),
  }), /некорректный результат/);
});

test('network error handled', async () => {
  await assert.rejects(analyzeMeetingTranscript('Встреча', {
    fetchImpl: async () => { throw new TypeError('Network request failed'); },
  }), /подключиться к серверу/);
});

test('timeout is informative', async () => {
  await assert.rejects(analyzeMeetingTranscript('Встреча', {
    timeoutMs: 10,
    fetchImpl: async (_url, options) => new Promise((_, reject) => {
      options.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
    }),
  }), /Время ожидания истекло/);
});
