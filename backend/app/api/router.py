from fastapi import APIRouter
from app.api.routers.meetings import router as meetings_router

api_router = APIRouter(prefix="/api")
api_router.include_router(meetings_router)


@api_router.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
