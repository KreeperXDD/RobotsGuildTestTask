import { useRef, useState } from "react";
import { analyzeMeetingTranscript, validateTranscript } from "../api/meetAPI";

export function useMeetingAnalysis() {
    const [text, setText] = useState ('');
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
        if(busy.current) return;
        
        setValidationError('');
        setApiError('');

        const error = validateTranscript(text);

        if(error) {
            setValidationError(error);
            return
        }

        busy.current = true;

        setIsLoading(true);
        setResult(null);

        try {
            const data = await analyzeMeetingTranscript(text);
            setResult(data);
        } catch (error) {
            setApiError(error.message || 'Не удалос обработать встречу');
        } finally {
            busy.current = false;
            setIsLoading(false);
        }
    }

    return {
        text,
        changeText,
        analyze,
        validationError,
        apiError,
        isLoading,
        result
    };
}