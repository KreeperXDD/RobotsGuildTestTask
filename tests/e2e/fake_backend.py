"""Test-only FakeModel backend for browser smoke tests. Never use for deployment."""
import asyncio
from app.main import create_app
from app.api.dependencies import get_meeting_service
from app.services.meeting import MeetingService
from app.schemas.meeting import MeetingAnalysis, TaskItem
from app.core.errors import ModelTimeoutError

class Fake:
    calls = 0
    async def analyze(self, transcript):
        await asyncio.sleep(0.45)
        if 'Ошибка' in transcript:
            self.calls += 1
            if self.calls == 1:
                raise ModelTimeoutError()
        if 'Договорились выпустить' in transcript:
            return MeetingAnalysis(language='ru', summary='Команда договорилась выпустить первую версию в пятницу.', summary_evidence=['Договорились выпустить первую версию в пятницу.'], tasks=[
                TaskItem(action='Подготовить макет', assignee='Аня', deadline=None, evidence='Аня подготовит макет'),
                TaskItem(action='Проверить форму', assignee='Борис', deadline=None, evidence='Борис проверит форму'),
            ])
        if 'The team agreed' in transcript:
            return MeetingAnalysis(language='en', summary='The team agreed to release the first version on Friday.', summary_evidence=['The team agreed to release the first version on Friday.'], tasks=[
                TaskItem(action='Check the form', assignee='Mia', deadline='Wednesday', evidence='Mia will check the form by Wednesday.'),
                TaskItem(action='Prepare the layout', assignee='Alex', deadline=None, evidence='Alex will prepare the layout.'),
            ])
        return MeetingAnalysis(language='ru', summary='Обсудили итоги встречи.', summary_evidence=[transcript], tasks=[])

model = Fake()
app = create_app()
app.dependency_overrides[get_meeting_service] = lambda: MeetingService(model)
