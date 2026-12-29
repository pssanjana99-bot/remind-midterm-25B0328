"""MID-TERM task B - timebot.py  (fill in every TODO)

Save the time of every question in a JSON file. On every rerun, check whether any
question is older than QUIZ_AFTER_MINUTES and not yet quizzed -> quiz on it.
"""
from datetime import datetime, timedelta
import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel
import streamlit as st

from logic import parse_grade

load_dotenv()

DATA_FILE = "timebot_memory.json"
QUIZ_AFTER_MINUTES = 10
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")


class GradeOut(BaseModel):
    grade: int
    feedback: str


def get_client() -> genai.Client:
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def load() -> dict:
    # TODO 1: safe-load the JSON file (missing / empty file -> {"items": []})
    if not os.path.exists(DATA_FILE):
        return {"items": []}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {"items": []}

    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return {"items": []}
    return data


def save(data: dict) -> None:
    # TODO 2
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def due_items(data: dict, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now()
    # TODO 3: return items where quizzed is False and now - asked_at >= QUIZ_AFTER_MINUTES
    #   hint: datetime.fromisoformat(item["asked_at"]) and timedelta(minutes=...)
    threshold = timedelta(minutes=QUIZ_AFTER_MINUTES)
    items = data.get("items", []) if isinstance(data, dict) else []
    due: list[dict] = []

    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get("quizzed") is True:
            continue
        asked_raw = item.get("asked_at")
        if not isinstance(asked_raw, str) or not asked_raw:
            continue
        try:
            asked_at = datetime.fromisoformat(asked_raw)
        except ValueError:
            continue
        if now - asked_at >= threshold:
            due.append(item)

    return due


def grade_quiz_answer(query: str, reference_answer: str, student_answer: str) -> dict | None:
    client = get_client()
    prompt = (
        "Grade the student's answer on a 0, 1, or 2 scale.\n"
        "0 = incorrect/blank, 1 = partially right, 2 = accurate.\n"
        f"Topic: {query}\n"
        f"Reference answer: {reference_answer}\n"
        f"Student answer: {student_answer}"
    )
    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GradeOut,
        ),
    )
    raw = resp.text or ""
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = raw
    return parse_grade(parsed)


# TODO 4: build the chat UI. Store each question as
#   {"query": ..., "answer": ..., "asked_at": datetime.now().isoformat(), "quizzed": False}
# TODO 5: before showing the input box, call due_items(); if one is due, quiz on it.
# Hint for testing: set QUIZ_AFTER_MINUTES = 1 while developing.

st.title("⏱️ Timebot")
st.session_state.setdefault("messages", [])

data = load()
due = due_items(data, datetime.now())
active_due = due[0] if due else None

for m in st.session_state.messages:
    st.chat_message(m["role"]).markdown(m["content"])

if active_due is not None:
    quiz_prompt = f"Due review (≥ {QUIZ_AFTER_MINUTES} min old): Explain **{active_due['query']}** in your own words."
    st.warning(quiz_prompt)

    if ans := st.chat_input("Answer the overdue quiz first..."):
        st.session_state.messages.append({"role": "user", "content": ans})
        graded = grade_quiz_answer(
            query=active_due["query"],
            reference_answer=active_due.get("answer", ""),
            student_answer=ans,
        )
        if graded is None:
            reply = "Could not parse a valid grade (0, 1, or 2). Try again."
        else:
            reply = f"**Grade: {graded['grade']}/2** — {graded['feedback']}"
            for item in data["items"]:
                if item is active_due or (
                    item.get("query") == active_due.get("query")
                    and item.get("asked_at") == active_due.get("asked_at")
                ):
                    item["quizzed"] = True
                    break
            save(data)

        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()
else:
    if user := st.chat_input("Ask anything..."):
        st.session_state.messages.append({"role": "user", "content": user})
        client = get_client()
        resp = client.models.generate_content(model=MODEL, contents=user)
        reply = resp.text or ""
        st.session_state.messages.append({"role": "assistant", "content": reply})

        data["items"].append({
            "query": user,
            "answer": reply,
            "asked_at": datetime.now().isoformat(),
            "quizzed": False,
        })
        save(data)
        st.rerun()