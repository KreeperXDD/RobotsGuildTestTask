import { useState } from 'react';

export function formatMeetingResult(result) {
  const english = result.language === 'en';
  const labels = english
    ? ['Meeting summary', 'Action items', 'Due:', 'No action items were agreed.']
    : ['Резюме встречи', 'Задачи', 'Срок:', 'Конкретные задачи не обсуждались.'];
  const tasks = result.tasks.length
    ? result.tasks.map((item) =>
        `• ${item.assignee ? item.assignee + ' — ' : ''}${item.action}${item.deadline ? ' (' + labels[2] + ' ' + item.deadline + ')' : ''}`
      ).join('\n')
    : labels[3];
  return `${labels[0]}\n${result.summary}\n\n${labels[1]}\n${tasks}`;
}

export function AnalysisResult({ result }) {
  const [copyState, setCopyState] = useState('');
  async function copy() {
    try {
      await navigator.clipboard.writeText(formatMeetingResult(result));
      setCopyState('Скопировано');
    } catch {
      setCopyState('Не удалось скопировать. Выделите текст вручную.');
    }
  }

  return (
    <div className="result-content">
      <div className="panel-head result-head">
        <div>
          <h2>Результат анализа</h2>
          <p>{result.language === 'en' ? 'English · Simplified Technical English' : 'Язык исходного текста · Ясный технический стиль'}</p>
        </div>
        <button type="button" className="btn secondary copy-btn" onClick={copy}>Копировать</button>
      </div>
      {copyState && <p className="copy-message" role="status">{copyState}</p>}
      <section className="summary-section" aria-labelledby="summary-title">
        <h3 id="summary-title">Резюме встречи</h3>
        <p className="summary-text">{result.summary}</p>
        {result.summary_evidence.length > 0 && (
          <details className="evidence">
            <summary>Фрагменты расшифровки</summary>
            {result.summary_evidence.map((quote, i) => <blockquote key={i}>{quote}</blockquote>)}
          </details>
        )}
      </section>
      <section className="tasks-section" aria-labelledby="tasks-title">
        <div className="section-head">
          <h3 id="tasks-title">Задачи</h3>
          <span className="count">{result.tasks.length}</span>
        </div>
        {result.tasks.length === 0 ? (
          <div className="empty-tasks">На этой встрече конкретные задачи не обсуждались.</div>
        ) : (
          <ol className="task-list">
            {result.tasks.map((task, index) => (
              <li key={index} className="task-card">
                <div className="task-line">
                  <span className="task-number" aria-hidden="true">{String(index + 1).padStart(2, '0')}</span>
                  <div className="task-body">
                    <p className="task-action">{task.action}</p>
                    {(task.assignee || task.deadline) && (
                      <dl className="task-meta">
                        {task.assignee && <div><dt>Ответственный</dt><dd>{task.assignee}</dd></div>}
                        {task.deadline && <div><dt>Срок</dt><dd>{task.deadline}</dd></div>}
                      </dl>
                    )}
                    <details className="evidence">
                      <summary>Источник</summary>
                      <blockquote>{task.evidence}</blockquote>
                    </details>
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
