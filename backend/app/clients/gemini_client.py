"""Gemini adapter using Google's documented OpenAI-compatible endpoint."""
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import (
    InvalidModelOutputError,
    ModelConfigurationError,
    ModelRateLimitError,
    ModelTimeoutError,
    ModelUnavailableError,
)
from app.prompts.meeting import SYSTEM_PROMPT
from app.schemas.meeting import MeetingAnalysis

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class GeminiMeetingClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def analyze(self, transcript: str) -> MeetingAnalysis:
        key = self.settings.gemini_api_key.get_secret_value().strip()
        if not key or key == "your_gemini_api_key":
            raise ModelConfigurationError()

        from openai import (
            APIConnectionError,
            APIError,
            APITimeoutError,
            AsyncOpenAI,
            AuthenticationError,
            BadRequestError,
            ContentFilterFinishReasonError,
            LengthFinishReasonError,
            NotFoundError,
            PermissionDeniedError,
            RateLimitError,
        )

        try:
            async with AsyncOpenAI(
                api_key=key,
                base_url=GEMINI_BASE_URL,
                timeout=self.settings.gemini_timeout_seconds,
                max_retries=0,
            ) as client:
                completion = await client.chat.completions.parse(
                    model=self.settings.gemini_model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": transcript},
                    ],
                    response_format=MeetingAnalysis,
                    max_tokens=6000,
                )
        except (AuthenticationError, PermissionDeniedError, NotFoundError, BadRequestError) as exc:
            raise ModelConfigurationError() from exc
        except APITimeoutError as exc:
            raise ModelTimeoutError() from exc
        except RateLimitError as exc:
            raise ModelRateLimitError() from exc
        except (ValidationError, ValueError, ContentFilterFinishReasonError, LengthFinishReasonError) as exc:
            raise InvalidModelOutputError() from exc
        except (APIConnectionError, APIError) as exc:
            raise ModelUnavailableError() from exc

        if not completion.choices:
            raise InvalidModelOutputError()
        choice = completion.choices[0]
        if choice.finish_reason != "stop" or choice.message.refusal or choice.message.parsed is None:
            raise InvalidModelOutputError()
        return choice.message.parsed
