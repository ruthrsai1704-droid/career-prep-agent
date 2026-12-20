"""
Module 4 · Planner: write my plan

    In:   name, company, role, matches (from Module 3) and score
    Out:  {"plan": ["Day 1: ...", ... 7 days], "questions": [{"q": "...", "why": "..."}, ... 5],
           "message": "Hi, I'm Priya ..."}

Check it:  python check.py planner

FOLLOW ALONG: this file is complete and runs as it is. The mentor explains it on the big screen,
stopping at each "# TODO n:" part (Ctrl+F, then TODO). Each part ends at its "(end of TODO n)"
line. Read along with the mentor: no typing needed. Then run the check.
"""
# ---- The tools this file uses ----
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

load_dotenv()


# ---- The shape we want the AI to give back ----
class Question(BaseModel):
    q: str = Field(description="the interview question")
    why: str = Field(description="one sentence: why they would ask it")


class Plan(BaseModel):
    # TODO 1: three fields, each with a Field(description=...): plan (a list of str, 7 days),
    #         questions (a list of Question, 5) and message (a str, under 80 words)
    plan: list[str] = Field(description="exactly 7 items, 'Day 1: ...' to 'Day 7: ...'")
    questions: list[Question] = Field(description="exactly 5 likely interview questions")
    message: str = Field(description="a short message to the recruiter, under 80 words")
    # (end of TODO 1)


# ---- The function the agent calls ----
def make_plan(name, company, role, matches, score):
    # 1. Describe the student's position in plain words for the AI
    lines = [
        f"- {m['skill']} ({m['importance']}): {m['level']}"
        + (f", proof: \"{m['proof']}\"" if m["proof"] else "")
        for m in matches
    ]
    # TODO 2: the prompt: who, the role, the score and the skill lines, then three asks:
    #         a 7-day plan, 5 interview questions with why, a recruiter message under 80 words
    prompt = (
        f"{name} is preparing for the {role} role at {company}. Match score: {score}%.\n"
        "Skills (importance: level, proof):\n" + "\n".join(lines) + "\n\n"
        "1. Write a 7-day preparation plan, one line per day, 'Day 1: ...'. "
        "Spend most days on missing and partial skills, must-have ones first.\n"
        "2. Write 5 likely interview questions: some about the strong proofs, some about the gaps. "
        "For each, say in one sentence why they would ask it.\n"
        f"3. Write a short, polite message from {name} to a recruiter at {company}: mention 1 or 2 "
        f"strong proofs, the role, and what {name} is working on this week. Under 80 words, signed {name}."
    )
    # (end of TODO 2)

    # 2. One AI call, structured answer
    llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0, reasoning_effort="low", max_retries=4)
    # TODO 3: ask the AI for an answer in the Plan shape, then .invoke(prompt)
    result = llm.with_structured_output(Plan, method="json_schema", strict=True).invoke(prompt)
    # (end of TODO 3)

    # 3. Return plain Python data, exactly as the card says
    return {
        "plan": result.plan[:7],
        "questions": [q.model_dump() for q in result.questions[:5]],
        "message": result.message,
    }
