import { useRef, useState } from 'react';
import { analyzeMeetingTranscript, validateTranscript } from '../api/meetingApi.js';

export function useMeetingAnalysis() {
  const [text, setText] = useState('');
  const [validationError, setValidationError] = useState('');
  const [apiError, setApiError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState(null);
  const busy = useRef(false);

  function changeText(value) {
    if (busy.current) return;
    setText(value);
    setValidationError('');
    setApiError('');
    setResult(null);
  }

  async function analyze() {
    if (busy.current) return;
    setValidationError('');
    setApiError('');
    const error = validateTranscript(text);
    if (error) {
      setValidationError(error);
      return;
    }
    busy.current = true;
    setIsLoading(true);
    setResult(null);
    try {
      setResult(await analyzeMeetingTranscript(text));
    } catch (error) {
      setApiError(error.message || 'Не удалось обработать встречу.');
    } finally {
      busy.current = false;
      setIsLoading(false);
    }
  }

  return { text, changeText, analyze, validationError, apiError, isLoading, result };
}
