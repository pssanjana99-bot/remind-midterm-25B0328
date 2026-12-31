# Re-Mind mid-term — <your name> (<roll number>)

## Required structure (do not rename files)
```
logic.py          pure functions — autograded
counterbot.py     Streamlit: quizzes after every 5 questions (uses logic.should_quiz / pick_topic)
timebot.py        Streamlit: quizzes on questions older than 10 min (uses logic.due_items)
gradebot.py       Streamlit: either bot + JSON grader (uses logic.parse_grade), grades saved to JSON
tests/            public tests — must pass: python -m pytest -q
requirements.txt
README.md         this file, filled in
```
## Demo
Screen recording (≤ 2 min, unlisted YouTube / Drive link): <link>

## How I built it (5–10 lines)
- Kept all quiz-trigger, topic-selection, due-item, and grade-parsing functions pure in `logic.py` so `pytest` can test them independently of Streamlit.
- Built `counterbot.py` to answer normally and interrupt with a quiz on one of the recent questions after every 5 questions.
- Built `timebot.py` to persist questions with ISO timestamps in JSON and trigger a due review on reruns once an unquizzed item is at least 10 minutes old.
- Built `gradebot.py` to grade answers using Gemini in JSON mode (`0`/`1`/`2` + feedback), validate with `logic.parse_grade`, and append records to `grades.json`.
- Verified the suite with `python -m pytest -q` and kept `.env` out of Git.
  
## What I'd improve
- Avoid repeating recently quizzed topics across consecutive sessions.
- Add a clean reset button for local demo runs.
- 
## AI tools used and for what
- Gemini: used occasionally as a sounding board to double-check `pytest` edge cases.
