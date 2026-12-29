"""Optional live evaluation. Each case makes one real request to the selected provider."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.clients.factory import create_meeting_model
from app.core.config import Settings
from app.services.meeting import MeetingService


def check_case(case: dict, result) -> list[str]:
    issues = []
    if result.language != case["language"]:
        issues.append("output language")
    if len(result.tasks) != len(case["expected"]):
        issues.append("task count")
    remaining = list(result.tasks)
    for expected in case["expected"]:
        index = next((
            i for i, task in enumerate(remaining)
            if all(keyword.casefold() in task.action.casefold()
                   for keyword in expected["action_contains"])
        ), None)
        if index is None:
            issues.append(f"missing action: {expected['action_contains']}")
            continue
        found = remaining.pop(index)
        if found.assignee != expected["assignee"]:
            issues.append(f"assignee: {expected['action_contains']}")
        if found.deadline != expected["deadline"]:
            issues.append(f"deadline: {expected['action_contains']}")
    if remaining:
        issues.append("unmatched actions")
    for keyword in case["summary_contains"]:
        if keyword.casefold() not in result.summary.casefold():
            issues.append(f"summary keyword: {keyword}")
    return issues


async def evaluate(args):
    settings = Settings(_env_file=ROOT / "backend" / ".env")
    key_name = "GEMINI_API_KEY" if settings.ai_provider == "gemini" else "OPENAI_API_KEY"
    key = (settings.gemini_api_key if settings.ai_provider == "gemini" else settings.openai_api_key).get_secret_value().strip()
    if not key or key in ("your_api_key", "your_gemini_api_key"):
        raise SystemExit(f"Set {key_name} in backend/.env first.")
    cases = json.loads((ROOT / "evaluations" / "cases.json").read_text(encoding="utf-8"))
    if args.case:
        cases = [case for case in cases if case["id"] == args.case]
        if not cases:
            raise SystemExit("Unknown case ID.")
    service = MeetingService(create_meeting_model(settings))
    records = []
    for case in cases:
        try:
            result = await service.analyze_transcript(case["transcript"])
            issues = check_case(case, result)
            record = {"id": case["id"], "issues": issues, "result": result.model_dump()}
        except Exception as error:
            record = {"id": case["id"], "issues": [type(error).__name__]}
        records.append(record)
        print(f"{'FAIL' if record['issues'] else 'PASS'} {case['id']}: {', '.join(record['issues']) or 'ok'}")
    passed = sum(not record["issues"] for record in records)
    data = {"provider": settings.ai_provider, "model": settings.gemini_model if settings.ai_provider == "gemini" else settings.openai_model, "passed": passed, "total": len(records), "cases": records}
    output = ROOT / "evaluations" / "evaluation_results.json"
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{passed}/{len(records)} passed. Saved: {output}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="Run only one case by ID.")
    parser.add_argument("--live", action="store_true", help="Explicitly allow real API calls (may incur cost).")
    args = parser.parse_args()
    if not args.live:
        parser.error("Add --live to permit real requests to the configured provider.")
    raise SystemExit(asyncio.run(evaluate(args)))
