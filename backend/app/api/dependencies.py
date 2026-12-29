from fastapi import Depends

from app.clients.factory import create_meeting_model
from app.core.config import Settings, get_settings
from app.services.meeting import MeetingService


def get_meeting_service(settings: Settings = Depends(get_settings)) -> MeetingService:
    return MeetingService(create_meeting_model(settings))
