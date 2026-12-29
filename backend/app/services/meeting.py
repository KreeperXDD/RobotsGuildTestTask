from app.clients.openai_client import MeetingModel
from app.core.errors import InvalidModelOutputError
from app.schemas.meeting import MeetingAnalysis


def normalized(value: str) -> str:
    """Allow only insignificant whitespace differences in an evidence excerpt."""
    return " ".join(value.split())


def contains_text(source: str, fragment: str) -> bool:
    fragment = normalized(fragment)
    return bool(fragment) and fragment in normalized(source)


def validate_grounding(transcript: str, result: MeetingAnalysis) -> MeetingAnalysis:
    """Reject unsupported quotes; remove metadata with no explicit textual anchor.

    This is a lexical check, not a semantic proof that the source entails a claim.
    """
    if not result.summary.strip() or not result.summary_evidence:
        raise InvalidModelOutputError()
    if any(not contains_text(transcript, quote) for quote in result.summary_evidence):
        raise InvalidModelOutputError()

    tasks = []
    for task in result.tasks:
        if not task.action.strip() or not contains_text(transcript, task.evidence):
            raise InvalidModelOutputError()
        # Model instructions require metadata to be copied from the task-specific quote.
        # If the copy is absent, omit the field rather than showing an unsupported fact.
        assignee = task.assignee if task.assignee and contains_text(task.evidence, task.assignee) else None
        deadline = task.deadline if task.deadline and contains_text(task.evidence, task.deadline) else None
        tasks.append(task.model_copy(update={"assignee": assignee, "deadline": deadline}))
    return result.model_copy(update={"tasks": tasks})


class MeetingService:
    def __init__(self, model: MeetingModel) -> None:
        self.model = model

    async def analyze_transcript(self, transcript: str) -> MeetingAnalysis:
        result = await self.model.analyze(transcript)
        return validate_grounding(transcript, result)
