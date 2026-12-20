# AI Career Prep Agent

Give it your resume and a company. It researches the company on the web, checks your
resume line by line, and gives you a match score with proof, a 7-day preparation plan,
5 likely interview questions and a message for the recruiter.

**Live demo:** https://YOUR-APP-NAME.streamlit.app  ← put your link here
**Built with:** LangGraph · LangChain · Groq · Tavily · ChromaDB · Streamlit

![Screenshot of the app](screenshot.png) <!-- add a screenshot called screenshot.png -->

## How it works

```mermaid
flowchart LR
    A[Resume PDF + company + role] --> B[1 · Reader<br/>pypdf + Groq]
    B --> C[2 · Researcher<br/>Tavily + Groq]
    C -->|fewer than 5 skills: search wider| C
    C --> D[3 · Matcher<br/>ChromaDB + Groq]
    D --> E[4 · Planner<br/>Groq]
    E --> F[Report: score, plan, questions, message]
```

1. **Reader** reads the resume PDF and asks the AI for the name and skills.
2. **Researcher** searches the web three ways and lists up to 8 skills the company wants,
   each marked must-have or nice-to-have, with its source. If it finds too few, it decides
   to search again, wider.
3. **Matcher** uses ChromaDB vector search to find the resume line that proves each skill,
   asks the AI to judge it (strong, partial or missing), and calculates the score with a
   fixed formula: must = 2, nice = 1; strong = 1, partial = 0.5, missing = 0.
4. **Planner** writes the 7-day plan, the interview questions and the recruiter message.

LangGraph connects the four steps into one agent (`graph.py`), and Streamlit is the screen
(`app.py`). Uploaded resumes are read in memory and never stored.

## What I added

<!-- Your Level-up feature: what it does and why. -->

## Run it yourself

```
git clone https://github.com/YOUR-NAME/career-prep-agent
cd career-prep-agent
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
cp .env.example .env        # then add your name, Groq key and Tavily key
python -m streamlit run app.py
```

Free keys: [Groq](https://console.groq.com) (AI) and [Tavily](https://tavily.com) (web search).

---

Built at the Intellea × IET CLN GenAI Workshop, December 2026.
