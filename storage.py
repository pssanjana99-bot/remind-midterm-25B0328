from __future__ import annotations

from datetime import datetime
import json
import os
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

load_dotenv()

DATA_FILE = "chat_history.json"
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


class GradeSchema(BaseModel):
    grade: int
    feedback: str


def get_client() -> genai.Client:
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def load_data(path: str = DATA_FILE) -> dict[str, list[dict[str, Any]]]:
    if not os.path.exists(path):
        return {"interactions": []}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {"interactions": []}

    if not isinstance(data, dict) or not isinstance(data.get("interactions"), list):
        return {"interactions": []}
    return data


def save_data(data: dict[str, list[dict[str, Any]]], path: str = DATA_FILE) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def save_interaction(
    query: str,
    response: str,
    now: datetime | None = None,
    path: str = DATA_FILE,
) -> dict[str, list[dict[str, Any]]]:
    now = now or datetime.now()
    data = load_data(path)
    data["interactions"].append({
        "id": str(uuid4()),
        "query": query,
        "response": response,
        "time": now.isoformat(),
        "quizzed": False,
    })
    save_data(data, path)
    return data


def mark_quizzed(item_id: Any, path: str = DATA_FILE) -> None:
    data = load_data(path)
    for item in data["interactions"]:
        if item.get("id") == item_id:
            item["quizzed"] = True
    save_data(data, path)