from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_meeting_service
from app.core.errors import InvalidModelOutputError, ModelTimeoutError
from app.main import create_app
from app.schemas.meeting import MeetingAnalysis, TaskItem
from app.services.meeting import MeetingService, validate_grounding

TRANSCRIPT = (
    "Договорились выпустить первую версию в пятницу. "
    "Аня подготовит макет, Борис проверит форму."
)


def result() -> MeetingAnalysis:
    return MeetingAnalysis(
        language="ru",
        summary="Команда договорилась выпустить первую версию в пятницу.",
        summary_evidence=["Договорились выпустить первую версию в пятницу."],
        tasks=[
            TaskItem(action="Подготовить макет", assignee="Аня", deadline=None, evidence="Аня подготовит макет"),
            TaskItem(action="Проверить форму", assignee="Борис", deadline=None, evidence="Борис проверит форму"),
        ],
    )


class FakeModel:
    def __init__(self, response: MeetingAnalysis | None = None, error: Exception | None = None):
        self.response = response or result()
        self.error = error
        self.calls: list[str] = []

    async def analyze(self, transcript: str) -> MeetingAnalysis:
        self.calls.append(transcript)
        if self.error:
            raise self.error
        return self.response


@pytest.fixture
def setup() -> Iterator[tuple[TestClient, FakeModel]]:
    fake = FakeModel()
    application = create_app()
    application.dependency_overrides[get_meeting_service] = lambda: MeetingService(fake)
    with TestClient(application) as client:
        yield client, fake


def test_health(setup):
    client, _ = setup
    assert client.get("/api/health").json() == {"status": "ok"}


@pytest.mark.parametrize("payload", [{"text": ""}, {"text": "   \n"}, {}, {"text": 123}, {"text": "x" * 30001}])
def test_invalid_inputs_do_not_call_model(setup, payload):
    client, model = setup
    assert client.post("/api/meetings/analyze", json=payload).status_code == 422
    assert model.calls == []


def test_success_and_no_inferred_deadlines(setup):
    client, model = setup
    response = client.post("/api/meetings/analyze", json={"text": f"  {TRANSCRIPT}  "})
    assert response.status_code == 200
    assert model.calls == [TRANSCRIPT]
    assert response.json() == result().model_dump()
    assert all(task["deadline"] is None for task in response.json()["tasks"])


def test_no_tasks(setup):
    client, model = setup
    model.response = MeetingAnalysis(
        language="ru",
        summary="Выручка выросла.",
        summary_evidence=["Выручка выросла."],
        tasks=[],
    )
    response = client.post("/api/meetings/analyze", json={"text": "Выручка выросла."})
    assert response.status_code == 200
    assert response.json()["tasks"] == []


def test_english_and_explicit_deadline(setup):
    client, model = setup
    transcript = "Mia will check the report by Tuesday."
    model.response = MeetingAnalysis(
        language="en", summary="Mia will check the report by Tuesday.",
        summary_evidence=[transcript],
        tasks=[TaskItem(action="Check the report", assignee="Mia", deadline="Tuesday", evidence=transcript)],
    )
    response = client.post("/api/meetings/analyze", json={"text": transcript})
    assert response.status_code == 200
    assert response.json()["language"] == "en"
    assert response.json()["tasks"][0]["deadline"] == "Tuesday"


def test_unsupported_owner_and_deadline_removed():
    analysis = result()
    analysis.tasks[0].assignee = "Иван"
    analysis.tasks[0].deadline = "пятницу"
    corrected = validate_grounding(TRANSCRIPT, analysis)
    assert corrected.tasks[0].assignee is None
    assert corrected.tasks[0].deadline is None
    assert analysis.tasks[0].deadline == "пятницу"


def test_invalid_task_quote_rejected(setup):
    client, model = setup
    model.response.tasks[0].evidence = "Невозможная цитата."
    response = client.post("/api/meetings/analyze", json={"text": TRANSCRIPT})
    assert response.status_code == 502
    assert "корректный результат" in response.json()["detail"]


@pytest.mark.parametrize("quotes", [[], [""], ["Неподтверждённая цитата"]])
def test_invalid_summary_quote_rejected(quotes):
    analysis = result()
    analysis.summary_evidence = quotes
    with pytest.raises(InvalidModelOutputError):
        validate_grounding(TRANSCRIPT, analysis)


def test_timeout_is_retryable(setup):
    client, model = setup
    model.error = ModelTimeoutError()
    failure = client.post("/api/meetings/analyze", json={"text": TRANSCRIPT})
    assert failure.status_code == 504
    assert "ещё раз" in failure.json()["detail"]
    model.error = None
    success = client.post("/api/meetings/analyze", json={"text": TRANSCRIPT})
    assert success.status_code == 200
    assert model.calls == [TRANSCRIPT, TRANSCRIPT]


def test_unexpected_error_does_not_expose_secret(setup):
    client, model = setup
    model.error = RuntimeError("SECRET-TEST-VALUE")
    response = client.post("/api/meetings/analyze", json={"text": TRANSCRIPT})
    assert response.status_code == 500
    assert "SECRET-TEST-VALUE" not in response.text
