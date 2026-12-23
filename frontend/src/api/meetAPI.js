export function validateTranscript(text)
{
    if (typeof text !== 'string' || !text.trim())
    {
        return 'Введите текст';
    }
}

const DEFAULT_API_URL = (import.meta.env?.VITE_API_URL || '').replace(/\/$/, '' );

function isValidAnalysis(data) {
    return data &&
    ['ru', 'en', 'other'].includes(data.language) && 
    typeof data.summary === 'string' &&
    Boolean(data.summary.trim()) &&
    Array.isArray(data.summary_evidence) &&
    data.sunmmary_evidence.every(
        item => typeof item === 'string'
    ) &&
    Array.isArray(data.tasks) &&
    data.tasks.every(task => task &&
        typeof task.action === 'string' &&
        (task.assignee === null || typeof task.assignee === 'string') &&
        (task.deadline === null || typeof task.deadline === 'string') &&
        typeof task.evidence === 'string'
    );
}

export async function analyzeMeetingTranscript(text, {
    fetchImp = globalThis.fetch,
    baseUrl = DEFAULT_API_URL,
    timeoutMs = 95_000
} = {}) {
    
    const validation = validateTranscript(text);
    if(validation) {
        throw new Error(validation)
    }

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
        const respons  = await fetchImp(`${baseUrl.replace(/\/$/, '')}/api/meetings/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                Accept: 'application/json'
            },
            body : JSON.stringify({text: text.trim()}),
            signal: controller.signal
        });

        const data = await respons.json().catch(() => null);

        if (!respons.ok) {
            const message = typeof data?.detail === 'string' ? data.detail : 'Сервер не смог обработать';
            throw new Error(message)
        }

        if(!isValidAnalysis(data)) {
            throw new Error('некоретктный результат');
        }

        return data;
    } catch (error) {
        
        if (error.name === 'AbortError' || controller.signal.aborted) {
            throw new Error('Время ожидания истекло');
        }
        
        if (error instanceof TypeError) {
            throw new Error('Не удалос подлкбчится в серверу');
        }

        throw error;
    } finally{
        clearTimeout(timeoutId);
    }
}