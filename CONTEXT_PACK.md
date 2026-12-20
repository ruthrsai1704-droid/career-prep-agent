# Context pack

**For your own changes after today** (the Level-up week): paste everything below the line
under your request to the AI. It tells the AI which libraries you have and how to use them
today, so it doesn't write old code that no longer works. (Today's prompts in WORKSHOP.md
already include what they need: you don't paste this under those.)

---

CONTEXT PACK (rules for the code you write me)

- Python 3.12. Use ONLY these libraries: pypdf, langchain-groq, langchain-core, pydantic,
  tavily-python, chromadb, python-dotenv, langgraph. Do NOT use langchain_community,
  OpenAI, requests, or any other library.
- Write plain Python functions with exactly the names and inputs I give you.
- Return plain Python dicts and lists (not Pydantic objects): use `.model_dump()`.
- Add a short comment above each block, written for a beginner.
- Give me only the code for the one file I ask for.
- No `if __name__ == "__main__":` test block: I test the file with `python check.py`.

Keys are in a .env file. Load them at the top of the file:

```python
import os
from dotenv import load_dotenv
load_dotenv()
```

Reading a PDF (pypdf):

```python
from pypdf import PdfReader
reader = PdfReader(pdf_path)
text = "\n".join(page.extract_text() or "" for page in reader.pages)
```

Asking the AI and getting structured data back (LangChain + Groq). Always create the
model exactly like this:

```python
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq

llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0,
               reasoning_effort="low", max_retries=4)

class ResumeInfo(BaseModel):                 # describe the shape you want back
    name: str = Field(description="the person's full name")
    skills: list[str] = Field(description="technical skills")

# Always add method="json_schema", strict=True: Groq then makes the AI fill the form exactly
result = llm.with_structured_output(ResumeInfo, method="json_schema", strict=True).invoke(
    "...your prompt text...")
# result.name, result.skills   (result.model_dump() gives a dict)
```

For a fixed set of answers, use `Literal`: `level: Literal["strong", "partial", "missing"]`
(`from typing import Literal`).

Web search (Tavily):

```python
from tavily import TavilyClient
tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
response = tavily.search("search words here", max_results=3)
for r in response["results"]:
    print(r["url"], r["title"], r["content"])
```

Vector search (ChromaDB), in memory:

```python
import uuid
import chromadb
client = chromadb.EphemeralClient()
collection = client.create_collection(name="resume_" + uuid.uuid4().hex[:8])
collection.add(documents=lines, ids=[str(i) for i in range(len(lines))])
found = collection.query(query_texts=["Python"], n_results=2)
closest_lines = found["documents"][0]        # the 2 lines closest in meaning to "Python"
client.delete_collection(collection.name)     # clean up at the end
```

Keep what you send to the AI short: at most the first 800 characters of each web page,
and at most the first 6000 characters of a resume.
