from app.clients.gemini_client import GeminiMeetingClient
from app.clients.openai_client import MeetingModel, OpenAIMeetingClient
from app.core.config import Settings


def create_meeting_model(settings: Settings) -> MeetingModel:
    if settings.ai_provider == "gemini":
        return GeminiMeetingClient(settings)
    return OpenAIMeetingClient(settings)
