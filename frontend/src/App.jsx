import { TranscriptForm } from './components/TranscriptForm.jsx';
import { AnalysisResult } from './components/AnalysisResult.jsx';
import { useMeetingAnalysis } from './hooks/useMeetingAnalysis.js';
import './App.css';

export default function App() {
  const meeting = useMeetingAnalysis();
  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></div>
            <div><strong>NoWater</strong><span>Aнализ встреч</span></div>
          </div>
        </div>
      </header>
      <main className="container">
        <div className="intro">
          <h1>От разговора к результату</h1>
          <p>Получите краткое резюме встречи и список согласованных задач из расшифровки.</p>
        </div>
        <div className="workspace">
          <TranscriptForm
            text={meeting.text}
            onTextChange={meeting.changeText}
            onSubmit={meeting.analyze}
            isLoading={meeting.isLoading}
            validationError={meeting.validationError}
          />
          <section className="panel result-panel" aria-label="Результат анализа" aria-busy={meeting.isLoading}>
            {meeting.isLoading ? (
              <div className="state" role="status" aria-live="polite">
                <span className="spinner" aria-hidden="true" />
                <h2>Анализируем встречу</h2>
                <p>Выделяем основные решения и проверяем список задач.</p>
              </div>
            ) : meeting.apiError ? (
              <div className="state" role="alert">
                <span className="state-symbol error-symbol" aria-hidden="true">!</span>
                <h2>Анализ не завершён</h2>
                <p>{meeting.apiError}</p>
                <button type="button" className="btn primary" onClick={meeting.analyze}>Повторить запрос</button>
              </div>
            ) : meeting.result ? (
              <AnalysisResult result={meeting.result} />
            ) : (
              <div className="state">
                <div className="document-mark" aria-hidden="true"><i /><i /><i /></div>
                <h2>Результат появится здесь</h2>
                <p>Добавьте расшифровку, чтобы получить резюме и задачи.</p>
              </div>
            )}
          </section>
        </div>
      </main>
    </>
  );
}
