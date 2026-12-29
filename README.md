**Meeting Summarizer**  
Веб-приложение для анализа текстовых расшифровок встреч. Пользователь получает краткое резюме, согласованные задачи и, если они названы в тексте, ответственных и сроки. Фрагменты исходного текста можно раскрыть для проверки результата.  
**Быстрый запуск с Docker**  
Нужны Docker и Docker Compose v2, а также действующий API-ключ выбранного провайдера (Google Gemini или OpenAI). Gemini добавлен для локальной разработки; исходное ТЗ перечисляет OpenAI, Anthropic и DeepSeek, поэтому использование Gemini для сдачи следует согласовать с работодателем.  
1. Создайте файл конфигурации:  
2. Linux/macOS:  
3.   
```  
cp backend/.env.example backend/.env  
   
```  
4. Windows PowerShell:  
5.   
```  
Copy-Item backend/.env.example backend/.env  
   
```  
6. Откройте `backend/.env`. По умолчанию пример выбирает Gemini: установите `AI_PROVIDER=gemini` и подставьте свой ключ в `GEMINI_API_KEY`. Для OpenAI установите `AI_PROVIDER=openai` и заполните `OPENAI_API_KEY`. Выберите доступную модель. Не добавляйте ключ в Git и не передавайте его в браузер.  
7. Из корня проекта выполните:  
8.   
```  
docker compose up --build  
   
```  
9. Откройте **http://localhost:3000**.  
Swagger UI: http://localhost:8000/docs. Проверка доступности API: http://localhost:8000/api/health. Health endpoint не вызывает языковую модель.  
Остановка: `docker compose down`.  
**Запуск без Docker**  
Рекомендуется Python 3.12 и Node.js 22 LTS. В разработке проверено на Python 3.12 и Node.js 24. Поддержка иных версий зависит от установленных библиотек.  
**Терминал 1 — Backend**  
```  
cd backend  
 python -m venv .venv  
 source .venv/bin/activate  
 # Windows PowerShell: .venv\Scripts\Activate.ps1  
 python -m pip install -r requirements.txt  
 cp .env.example .env  
 # Windows PowerShell: Copy-Item .env.example .env  
   
```  
Укажите ключ в `.env`, затем запустите:  
```  
uvicorn app.main:app --reload --port 8000  
   
```  
**Терминал 2 — Frontend**  
```  
cd frontend  
 npm ci  
 npm run dev  
   
```  
Откройте http://localhost:5173. Vite перенаправляет относительные запросы `/api/*` на backend. В Docker запросы проксирует Nginx. Клиент не привязан к localhost в production-сборке.  
**Переменные окружения**  
  
|  |  |  
| - | - |  
| **Переменная** |  **Назначение** |  
| `AI_PROVIDER` |  Выбор провайдера: `gemini` или `openai`. В примере окружения выбран Gemini; без переменной сохраняется OpenAI. |  
| `GEMINI_API_KEY` |  Секретный ключ Google Gemini API. Только на backend. |  
| `GEMINI_MODEL` |  Модель Gemini, по умолчанию `gemini-3.1-flash-lite`. Доступ и квоты зависят от проекта Google. |  
| `GEMINI_TIMEOUT_SECONDS` |  Тайм-аут Gemini (5–90 секунд, по умолчанию 60). |  
| `OPENAI_API_KEY` |  Секретный ключ OpenAI API, обязателен при выборе OpenAI. Только на backend. |  
| `OPENAI_MODEL` |  Модель OpenAI, по умолчанию `gpt-6.2-sol`. Доступ зависит от аккаунта и проекта. |  
| `OPENAI_TIMEOUT_SECONDS` |  Тайм-аут SDK (от 5 до 90 секунд, по умолчанию 60). |  
| `CORS_ORIGINS` |  JSON-массив допустимых origin при раздельном размещении frontend/backend. |  
| `VITE_API_URL` |  Необязательный публичный адрес API при отдельном развёртывании. Задаётся при сборке frontend. |  
| `BACKEND_URL` |  Необязательный адрес backend для Vite dev/preview proxy. |  
  
   
Чтобы сменить провайдера, измените `AI_PROVIDER`, заполните соответствующий API-ключ и укажите доступную модель. OpenAI-клиент использует Responses API; Gemini-клиент использует официально документированный Google OpenAI-compatible Chat Completions API. Оба возвращают одинаковую Pydantic-схему. После изменения .env при запуске Docker выполните `docker compose up -d --force-recreate backend`. OpenAI API тарифицируется отдельно от подписки ChatGPT. Google Gemini предлагает бесплатный уровень для части моделей с ограничениями; проверяйте квоты в Google AI Studio.  
**Архитектура**  
```  
React / native fetch  
         |  
  POST /api/meetings/analyze  
         |  
 FastAPI router -> Pydantic validation -> MeetingService  
                                             |  
                         GeminiMeetingClient / OpenAIMeetingClient  
                          instructions + transcript  
                             + Pydantic JSON schema  
                                             |  
                       Google Gemini API / OpenAI Responses API  
                                             |  
                            schema + grounding checks  
                                             |  
                              JSON -> React results  
   
```  
- **api/**: маршруты, контроллер и dependency injection.  
- **schemas/**: контракт HTTP-запроса и Structured Outputs.  
- **services/**: бизнес-логика и проверка текстовых оснований задач.  
- **clients/**: вызов модели. В тестах подменяется без изменения контроллера.  
- **prompts/**: системные инструкции.  
- **core/**: конфигурация и типы ошибок.  
- **frontend/src/api/**: нативный fetch, тайм-аут, валидация ответа.  
- **frontend/src/hooks/**: управление отправкой, ошибками, результатом.  
- **frontend/src/components/**: ввод и представление результата.  
База данных, RAG и HNSW не нужны: исходная расшифровка полностью передаётся модели. Поиск по историческим встречам или корпоративному справочнику — отдельное расширение проекта.  
**AI-подход**  
1. Модель получает системные правила отдельно от пользовательской расшифровки. Расшифровка трактуется как данные, а не инструкции.  
2. OpenAI SDK `responses.parse` (OpenAI) или `chat.completions.parse` на совместимом endpoint Google (Gemini) запрашивает выход по Pydantic-схеме. Поля `assignee` и `deadline` обязательны в JSON, но допускают `null`.  
3. Текст результата написан на языке встречи. Для русского и других языков применяются адаптированные принципы ясного технического языка. Для английского — более строгие правила написания в стиле ASD-STE100: короткие предложения, активный залог, последовательная терминология, императивные действия. Смысл, отрицания и условия сохраняются.  
4. Модель указывает дословные текстовые основания резюме и каждой задачи. Сервер проверяет наличие цитат в расшифровке (с нормализацией пробелов). Если указанное имя или срок отсутствует в цитате задачи, соответствующее поле обнуляется. Некорректные цитаты или пустой структурированный ответ приводят к понятной ошибке.  
5. Один запрос к модели на анализ, без автоматических повторов, для контроля расходов. Пользователь может вручную повторить запрос, не теряя текст.  
**Ограничение:** наличие дословной цитаты не доказывает смысловую связь каждого утверждения с источником. Промпт и лексические проверки снижают вероятность домыслов, но не гарантируют фактическую точность или защиту от всех prompt injections. Английский режим ориентирован на ASD-STE100, но не сертифицирован: полный официальный словарь и формальный проверяющий модуль не включены. Словарные и грамматические правила требуют отдельной проверки.  
Документация:  
- [Google Gemini OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai "https://ai.google.dev/gemini-api/docs/openai")  
- [Google Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing "https://ai.google.dev/gemini-api/docs/pricing")  
- [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs "https://developers.openai.com/api/docs/guides/structured-outputs")  
- [OpenAI model catalog](https://developers.openai.com/api/docs/models "https://developers.openai.com/api/docs/models")  
- [ASD-STE100 official site](https://www.asd-ste100.org/ "https://www.asd-ste100.org/")  
