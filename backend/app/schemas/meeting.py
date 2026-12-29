from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_TRANSCRIPT_LENGTH = 30_000


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=MAX_TRANSCRIPT_LENGTH)

    @field_validator("text", mode="before")
    @classmethod
    def trim_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class TaskItem(BaseModel):
    # No defaults: nullable fields are required by the Structured Outputs schema.
    model_config = ConfigDict(extra="forbid")
    action: str = Field(description="One agreed action in the transcript language.")
    assignee: str | None = Field(description="Exact name or role explicitly assigned.")
    deadline: str | None = Field(description="Exact deadline for this task; otherwise null.")
    evidence: str = Field(description="One verbatim passage supporting this task and its metadata.")


class MeetingAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language: Literal["ru", "en", "other"] = Field(
        description="Dominant language of the actual meeting content."
    )
    summary: str = Field(description="Short factual summary in the transcript language.")
    summary_evidence: list[str] = Field(description="Verbatim excerpts supporting the summary.")
    tasks: list[TaskItem] = Field(description="Only explicitly agreed tasks; [] if none.")
