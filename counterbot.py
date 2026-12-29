"""MID-TERM task A - counterbot.py  (fill in every TODO)

The bot answers normally, counts the student's questions and - WITHOUT being asked -
quizzes them on a random one of the last N questions when the counter hits N.
"""
import json
import os
import random

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from logic import parse_grade, pick_topic, should_quiz

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
N = 5


class GradeOut(BaseModel):
    grade: int
    feedback: str


def grade_answer(topic: str, question: str, answer: str) -> dict | None:
    prompt = (
        "Grade the student's answer on a 0, 1, or 2 scale.\n"
        "0 = incorrect/blank, 1 = partially right, 2 = accurate.\n"
        f"Topic: {topic}\n"
        f"Question: {question}\n"
        f"Answer: {answer}"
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


st.title("🔢 Counterbot")
st.session_state.setdefault("messages", [])
st.session_state.setdefault("recent_questions", [])
st.session_state.setdefault("pending_quiz", None)   # {"topic":..., "question":...}

for m in st.session_state.messages:
    st.chat_message(m["role"]).markdown(m["content"])

if user := st.chat_input():
    st.session_state.messages.append({"role": "user", "content": user})
    if st.session_state.pending_quiz:
        pending = st.session_state.pending_quiz
        # TODO 1: grade `user` against the pending quiz (use the JSON grader from examples/grader.py)
        graded = grade_answer(pending["topic"], pending["question"], user)
        # TODO 2: show the grade + feedback, then clear pending_quiz
        if graded is None:
            reply = "Could not parse a valid grade (0, 1, or 2). Try again."
        else:
            reply = f"**Grade: {graded['grade']}/2** — {graded['feedback']}"
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.session_state.pending_quiz = None
    else:
        # TODO 3: get a normal answer from Gemini and append it to messages
        resp = client.models.generate_content(model=MODEL, contents=user)
        reply = resp.text or ""
        st.session_state.messages.append({"role": "assistant", "content": reply})

        # TODO 4: add `user` to recent_questions
        st.session_state.recent_questions.append(user)

        # TODO 5: if len(recent_questions) == N -> pick one with random.choice, ask Gemini for a
        #         quiz question on it, store it in pending_quiz, show it, reset recent_questions
        if should_quiz(len(st.session_state.recent_questions), N):
            items = [{"topic": q} for q in st.session_state.recent_questions]
            picked = pick_topic(items, random.Random())
            topic = picked["topic"] if picked else random.choice(st.session_state.recent_questions)
            q_resp = client.models.generate_content(
                model=MODEL,
                contents=f"Write one short conceptual quiz question to test understanding of: {topic}",
            )
            quiz_q = (q_resp.text or f"Explain {topic} in your own words.").strip()
            st.session_state.pending_quiz = {"topic": topic, "question": quiz_q}
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Quick quiz on **{topic}**: {quiz_q}",
            })
            st.session_state.recent_questions = []
    st.rerun()