import logging

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_meeting_service
from app.core.errors import AnalysisError
from app.schemas.meeting import AnalyzeRequest, MeetingAnalysis
from app.services.meeting import MeetingService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.post("/analyze", response_model=MeetingAnalysis)
async def analyze_meeting(
    payload: AnalyzeRequest,
    service: MeetingService = Depends(get_meeting_service),
) -> MeetingAnalysis:
    try:
        return await service.analyze_transcript(payload.text)
    except AnalysisError as error:
        # Do not log transcripts, model responses, or API secrets.
        logger.warning("Meeting analysis failed: %s", type(error).__name__)
        raise HTTPException(status_code=error.status_code, detail=error.public_message) from error
    except Exception as error:
        logger.error("Unexpected analysis failure: %s", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Внутренняя ошибка сервера. Попробуйте ещё раз.",
        ) from error
