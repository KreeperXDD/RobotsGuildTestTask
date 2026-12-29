from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.schemas.meeting import MAX_TRANSCRIPT_LENGTH


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Meeting Summarizer API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        if any(error.get("type") == "string_too_long" for error in exc.errors()):
            detail = f"Текст не должен превышать {MAX_TRANSCRIPT_LENGTH} символов."
        else:
            detail = "Введите непустой текст встречи."
        return JSONResponse(status_code=422, content={"detail": detail})

    app.include_router(api_router)
    return app


app = create_app()
