"""
Module 1 · Reader: read my resume

    In:   pdf_path, a resume PDF, like "my_resume.pdf"
    Out:  {"name": "Priya Sharma", "skills": ["Python", "SQL", ...], "lines": ["Built a Flask API ...", ...]}

Check it:  python check.py reader

FOLLOW ALONG: this file is complete and runs as it is. The mentor explains it on the big screen,
stopping at each "# TODO n:" part (Ctrl+F, then TODO). Each part ends at its "(end of TODO n)"
line. Read along with the mentor: no typing needed. Then run the check.
"""
# ---- The tools this file uses ----
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field
from pypdf import PdfReader

load_dotenv()


# ---- The shape we want the AI to give back ----
class ResumeInfo(BaseModel):
    # TODO 1: two fields, each with a Field(description=...): name (a str) and skills (a list of str)
    name: str = Field(description="the person's full name, as written on the resume")
    skills: list[str] = Field(description="technical skills, tools and languages the person lists or uses")
    # (end of TODO 1)


# ---- The function the agent calls ----
def read_resume(pdf_path):
    # 1. Read all the text out of the PDF, page by page
    reader = PdfReader(pdf_path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    # 2. Keep the lines longer than 3 characters; Module 3 searches them for proof
    lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 3]
    if not lines:
        raise ValueError("This PDF has no readable text (it may be a scanned image). "
                         "Export the resume from Word or Google Docs as a PDF and try again.")

    # 3. Ask the AI for the name and the skills, as structured data
    # TODO 2: make the AI: ChatGroq with the model from .env, temperature 0, reasoning "low", 4 retries
    llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0, reasoning_effort="low", max_retries=4)
    # (end of TODO 2)
    # TODO 3: the prompt: find the name, list the technical skills (short names), then + text[:6000]
    prompt = (
        "Here is a resume. Find the person's name and list their technical skills, "
        "tools and programming languages. Use short names like 'Python' or 'SQL'.\n\n"
        + text[:6000]
    )
    # (end of TODO 3)
    # TODO 4: ask the AI for an answer in the ResumeInfo shape, then .invoke(prompt)
    info = llm.with_structured_output(ResumeInfo, method="json_schema", strict=True).invoke(prompt)
    # (end of TODO 4)

    # 4. Return plain Python data, exactly as the card says
    return {"name": info.name, "skills": info.skills, "lines": lines}
