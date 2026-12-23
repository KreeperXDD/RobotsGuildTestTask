from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods= ["*"],
)

class AnalyzeRequest(BaseModel):
    text: str

@app.post("/api/meetings/analyze")
async def analyze_meeting(request: AnalyzeRequest):
    print(f"Получаем текст: { request.text }", flush = True)

    return {
        "language": "ru",
        "summary": "Текстовый запрос пулче",
        "summary_evidence": [],
        "tasks": []
    }