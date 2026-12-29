from __future__ import annotations

from datetime import datetime, timedelta
import json
import random
import re
from typing import Any


def should_quiz(questions_since_quiz: int, n: int = 5) -> bool:
    if n <= 0 or questions_since_quiz <= 0:
        return False
    return questions_since_quiz % n == 0


def pick_topic(
    interactions: list[dict[str, Any]],
    rng: random.Random | None = None,
) -> Any:
    if not interactions:
        raise ValueError("interactions must not be empty")
    recent = interactions[-5:]
    picker = rng if rng is not None else random
    return picker.choice(recent)


def _parse_iso(ts: Any) -> datetime | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def due_items(
    interactions: list[dict[str, Any]],
    now: datetime,
    minutes: float = 10,
    quizzed_ids: set[Any] | list[Any] | None = None,
) -> list[dict[str, Any]]:
    done = set(quizzed_ids or [])
    threshold = timedelta(minutes=minutes)
    due: list[dict[str, Any]] = []

    for idx, item in enumerate(interactions):
        if not isinstance(item, dict):
            continue
        if item.get("quizzed") is True:
            continue
        item_id = item.get("id", idx)
        if item_id in done:
            continue
        ts = _parse_iso(item.get("asked_at") or item.get("time"))
        if ts is None:
            continue
        if now - ts >= threshold:
            due.append(item)

    return due


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    match = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return cleaned


def parse_grade(raw: Any) -> dict[str, Any]:
    fallback = {
        "grade": 1,
        "feedback": "Could not parse structured grade; defaulting to 1.",
    }

    if isinstance(raw, str):
        cleaned = _strip_code_fences(raw)
        if not cleaned:
            return fallback
        try:
            obj = json.loads(cleaned)
        except json.JSONDecodeError:
            return fallback
    else:
        obj = raw

    if not isinstance(obj, dict):
        return fallback

    raw_grade = obj.get("grade")
    if isinstance(raw_grade, bool):
        return fallback

    if isinstance(raw_grade, int):
        grade = raw_grade
    elif isinstance(raw_grade, str):
        s = raw_grade.strip()
        if s not in {"0", "1", "2"}:
            return fallback
        grade = int(s)
    else:
        return fallback

    if grade not in (0, 1, 2):
        return fallback

    feedback = obj.get("feedback")
    if not isinstance(feedback, str):
        feedback = ""

    return {"grade": grade, "feedback": feedback}