export function TranscriptForm({ text, onTextChange, onSubmit})
{
    return (
        <form onSubmit={onSubmit}>
            <h2>Расшифровка встреч</h2>

            <textarea value={text} onChange={(e) => onTextChange(e.target.value)} placeholder="Введите текст" rows={10}/>
            <button type="submit">
                Проанализировать встречу
            </button>
        </form>
    );
}