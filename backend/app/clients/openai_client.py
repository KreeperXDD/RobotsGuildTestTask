from typing import Protocol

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


class MeetingModel(Protocol):
    async def analyze(self, transcript: str) -> MeetingAnalysis: ...


class OpenAIMeetingClient:
    """Only this adapter knows how to call the model provider."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def analyze(self, transcript: str) -> MeetingAnalysis:
        key = self.settings.openai_api_key.get_secret_value().strip()
        if not key or key == "your_api_key":
            raise ModelConfigurationError()

        from openai import (
            APIConnectionError,
            APIError,
            APITimeoutError,
            AsyncOpenAI,
            AuthenticationError,
            BadRequestError,
            NotFoundError,
            PermissionDeniedError,
            RateLimitError,
        )

        try:
            async with AsyncOpenAI(
                api_key=key,
                timeout=self.settings.openai_timeout_seconds,
                max_retries=0,
            ) as client:
                response = await client.responses.parse(
                    model=self.settings.openai_model,
                    instructions=SYSTEM_PROMPT,
                    input=[{"role": "user", "content": transcript}],
                    text_format=MeetingAnalysis,
                    max_output_tokens=6000,
                    store=False,
                )
        except (AuthenticationError, PermissionDeniedError, NotFoundError, BadRequestError) as exc:
            raise ModelConfigurationError() from exc
        except APITimeoutError as exc:
            raise ModelTimeoutError() from exc
        except RateLimitError as exc:
            raise ModelRateLimitError() from exc
        except (ValidationError, ValueError) as exc:
            raise InvalidModelOutputError() from exc
        except (APIConnectionError, APIError) as exc:
            raise ModelUnavailableError() from exc

        if response.status != "completed" or response.output_parsed is None:
            raise InvalidModelOutputError()
        return response.output_parsed
