import { MAX_TRANSCRIPT_LENGTH } from '../api/meetingApi.js';

const EXAMPLES = [
  ['Загрузить пример', 'Договорились выпустить первую версию в пятницу. Аня подготовит макет, Борис проверит форму.']
];

export function TranscriptForm({ text, onTextChange, onSubmit, isLoading, validationError }) {
  function submit(event) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <form className="panel transcript-panel" onSubmit={submit}>
      <div className="panel-head">
        <div>
          <h2>Расшифровка встречи</h2>
          <p>Вставьте текст вашей встречи.</p>
        </div>
      </div>
      <div className="examples" aria-label="Примеры расшифровок">
        {EXAMPLES.map(([label, example]) => (
          <button type="button" className="chip" key={label}
            disabled={isLoading} onClick={() => onTextChange(example)}>
            {label}
          </button>
        ))}
      </div>
      <label htmlFor="transcript" className="sr-only">Текст расшифровки встречи</label>
      <textarea
        id="transcript"
        className={validationError ? 'transcript-input invalid' : 'transcript-input'}
        value={text}
        onChange={(event) => onTextChange(event.target.value)}
        onKeyDown={(event) => {
          if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
            event.preventDefault();
            onSubmit();
          }
        }}
        maxLength={MAX_TRANSCRIPT_LENGTH}
        placeholder="Например: команда согласовала дату релиза. Аня подготовит макет, Борис проверит форму..."
        disabled={isLoading}
        aria-invalid={Boolean(validationError)}
        aria-describedby={validationError ? 'transcript-error' : 'transcript-count'}
      />
      <div className="input-meta">
        {validationError
          ? <span id="transcript-error" className="field-error" role="alert">{validationError}</span>
          : <span>Ctrl / Cmd + Enter</span>}
        <span id="transcript-count">{text.length.toLocaleString('ru-RU')} / 30 000</span>
      </div>
      <div className="actions">
        <button type="submit" className="btn primary" disabled={isLoading}>
          {isLoading && <span className="spinner small" aria-hidden="true" />}
          {isLoading ? 'Анализируем…' : 'Проанализировать встречу'}
        </button>
        <button type="button" className="btn secondary" disabled={isLoading || !text}
          onClick={() => onTextChange('')}>Очистить</button>
      </div>
      <p className="privacy-note">Текст передаётся выбранному AI-провайдеру (OpenAI или Gemini) для анализа. Не вставляйте конфиденциальную информацию без разрешения.</p>
    </form>
  );
}
