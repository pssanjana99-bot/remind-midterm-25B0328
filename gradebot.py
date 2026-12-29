from __future__ import annotations

from datetime import datetime
import json
import os
from typing import Any

from google.genai import types
import streamlit as st

from logic import parse_grade, pick_topic, should_quiz
from storage import GradeSchema, get_client, load_data, MODEL, save_interaction

GRADES_FILE = "grades.json"


def append_grade_record(record: dict[str, Any], path: str = GRADES_FILE) -> None:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                entries = json.load(f)
        except (OSError, json.JSONDecodeError):
            entries = []
    else:
        entries = []

    if not isinstance(entries, list):
        entries = []

    entries.append(record)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)


def grade_quiz_answer(query: str, question: str, expected_context: str, user_answer: str) -> dict[str, Any] | None:
    client = get_client()
    prompt = (
        "Grade the student's quiz answer on a 0, 1, or 2 scale.\n"
        "0 = incorrect/blank, 1 = partially right, 2 = accurate.\n"
        f"Original query: {query}\n"
        f"Quiz question: {question}\n"
        f"Reference answer: {expected_context}\n"
        f"Student answer: {user_answer}"
    )
    resp = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GradeSchema,
        ),
    )
    return parse_grade(resp.text)


st.title("GradeBot (Counter + JSON Grader)")

st.session_state.setdefault("chat", [])
st.session_state.setdefault("questions_since_quiz", 0)
st.session_state.setdefault("pending_quiz", None)

for msg in st.session_state.chat:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

pending = st.session_state.pending_quiz
if pending:
    quiz_question = f"Explain what you learned about: {pending['query']}"
    st.info(f"Quiz time: {quiz_question}")

    if ans := st.chat_input("Your quiz answer..."):
        graded = grade_quiz_answer(
            query=pending["query"],
            question=quiz_question,
            expected_context=pending.get("response", ""),
            user_answer=ans,
        )

        if graded is None:
            grade_val: int | str = "?"
            feedback = "Could not parse valid grade JSON."
        else:
            grade_val = graded["grade"]
            feedback = graded["feedback"]

        append_grade_record({
            "query": pending["query"],
            "question": quiz_question,
            "answer": ans,
            "grade": grade_val,
            "feedback": feedback,
            "time": datetime.now().isoformat(),
        })

        reply = f"Grade: **{grade_val}/2** — {feedback}"
        st.session_state.chat.append({"role": "user", "content": ans})
        st.session_state.chat.append({"role": "assistant", "content": reply})
        st.session_state.pending_quiz = None
        st.session_state.questions_since_quiz = 0
        st.rerun()

elif user_input := st.chat_input("Ask anything..."):
    client = get_client()
    reply = client.models.generate_content(model=MODEL, contents=user_input).text or ""
    st.session_state.chat.append({"role": "user", "content": user_input})
    st.session_state.chat.append({"role": "assistant", "content": reply})
    data = save_interaction(user_input, reply)

    st.session_state.questions_since_quiz += 1
    if should_quiz(st.session_state.questions_since_quiz, n=5):
        topic = pick_topic(data["interactions"])
        if topic:
            st.session_state.pending_quiz = topic
    st.rerun()

"""gradebot.py - pick counterbot OR timebot and add the JSON grader.
Every quiz answer: send a grading prompt with response_mime_type="application/json",
parse it with logic.parse_grade, show grade + feedback, and append
{"query", "question", "answer", "grade", "feedback", "time"} to grades.json.
"""
# TODO
