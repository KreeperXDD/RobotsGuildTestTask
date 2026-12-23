import { useState } from "react";
import { TranscriptForm } from "./components/TranscriptForm";
import { analyzeMeetingTranscript } from "./api/meetAPI";

export default function App()
{
  const [text, setText] = useState('');
  const [error, setError] = useState('');

  async function handleSubmit(event){
    event.preventDefault();
    
    if(!text.trim())
    {
      setError('Введите текст встречи')
      return;
    }

    setError('');  

    try {
      console.log('текст острпвлен', text);
      const result = await analyzeMeetingTranscript(text);

      console.log('ответ сервера', result);
    } catch(error) {
      console.error(error);
      setError(error.message);
    }
  }

  return (
    <main>
      <h1>Meet</h1>
      <TranscriptForm
        text={text}
        onTextChange={setText}
        onSubmit={handleSubmit}
      />

      {error && <p>{error}</p>}
    </main>
  )
}