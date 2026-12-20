"""
Module 3 · Matcher: match my skills and score

    In:   resume_lines (from Module 1) and needed, the skills the company wants (from Module 2)
    Out:  match_skills() -> [{"skill": "Python", "importance": "must", "level": "strong",
                              "proof": "Built a Flask API ..."}, ...]
          match_score()  -> a number from 0 to 100, like 54

Check it:  python check.py matcher

FOLLOW ALONG: this file is complete and runs as it is. The mentor explains it on the big screen,
stopping at each "# TODO n:" part (Ctrl+F, then TODO). Each part ends at its "(end of TODO n)"
line. Read along with the mentor: no typing needed. Then run the check.
"""
# ---- The tools this file uses ----
import os
import uuid
from typing import Literal

import chromadb
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

load_dotenv()

# ---- The score rules: must = 2, nice = 1; strong = 1, partial = 0.5, missing = 0 ----
# TODO 1: the score rules above, as two dicts: WEIGHT (must, nice) and POINTS (strong, partial, missing)
WEIGHT = {"must": 2, "nice": 1}
POINTS = {"strong": 1, "partial": 0.5, "missing": 0}
# (end of TODO 1)


# ---- The shape we want the AI to give back ----
class Judgement(BaseModel):
    skill: str
    level: Literal["strong", "partial", "missing"] = Field(
        description="strong: proven in a project, internship or job; "
        "partial: only listed, or coursework; missing: not in the resume"
    )
    proof: str = Field(description="the exact resume line that proves it, or '' if missing")


class Judgements(BaseModel):
    judgements: list[Judgement]


# ---- The first function: find the proof for each skill ----
def match_skills(resume_lines, needed):
    # 1. Put every resume line into ChromaDB (in memory) so we can search by meaning
    client = chromadb.EphemeralClient()
    collection = client.create_collection(name="resume_" + uuid.uuid4().hex[:8])
    collection.add(documents=resume_lines, ids=[str(i) for i in range(len(resume_lines))])

    # 2. For each needed skill, find the 2 resume lines closest in meaning
    evidence = []
    for item in needed:
        # TODO 2: search by meaning: query_texts is [this skill], n_results is 2 (fewer if the resume is short)
        found = collection.query(query_texts=[item["skill"]], n_results=min(2, len(resume_lines)))
        # (end of TODO 2)
        evidence.append(f"Skill: {item['skill']}\nClosest resume lines: {found['documents'][0]}")
    client.delete_collection(collection.name)

    # 3. Ask the AI to judge every skill against its closest lines, in one call
    llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0, reasoning_effort="low", max_retries=4)
    # TODO 3: the prompt: strong, partial or missing for each skill, the exact proof line or '',
    #         every skill name kept as written; then + the evidence
    prompt = (
        "For each skill below, decide how well the resume lines prove it.\n"
        "strong = used in a project, internship or job; partial = only listed, or coursework; "
        "missing = not there. For proof, copy the exact line that proves it, or '' if missing.\n"
        "Keep every skill name exactly as written below.\n\n"
        + "\n\n".join(evidence)
    )
    # (end of TODO 3)
    # TODO 4: ask the AI for an answer in the Judgements shape, then .invoke(prompt)
    result = llm.with_structured_output(Judgements, method="json_schema", strict=True).invoke(prompt)
    # (end of TODO 4)

    # 4. Line the answers up with the needed skills, in the same order
    by_skill = {j.skill.lower(): j for j in result.judgements}
    same_length = len(result.judgements) == len(needed)
    matches = []
    for i, item in enumerate(needed):
        j = by_skill.get(item["skill"].lower()) or (result.judgements[i] if same_length else None)
        matches.append({
            "skill": item["skill"],
            "importance": item["importance"],
            "level": j.level if j else "missing",
            "proof": (j.proof if j and j.level != "missing" else ""),
        })
    return matches


# ---- The second function: the score, with plain Python ----
def match_score(matches):
    # 5. Python does the maths with the score rules above; the AI never makes up the number
    # TODO 5: total = the sum of the weights (no skills? return 0); earned = the sum of weight x points;
    #         return earned / total as a whole-number percentage
    total = sum(WEIGHT[m["importance"]] for m in matches)
    if total == 0:
        return 0
    earned = sum(WEIGHT[m["importance"]] * POINTS[m["level"]] for m in matches)
    return round(earned / total * 100)
    # (end of TODO 5)
