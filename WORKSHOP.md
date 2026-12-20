# Workshop guide: build your AI Career Prep Agent

Intellea × IET CLN · Saturday 19 December 2026 · 2:00 to 5:00 PM

Everything you need today is on this page: every command, every module card and every prompt.

## How today works

Your kit has the **complete code**: the screen (`app.py`), the wiring that joins the steps
into one agent (`graph.py`), and the four modules the agent runs. The heart of each module is
marked with `# TODO` notes: the shape of the AI's answer, the prompt, the AI call and, in
Module 3, the score. Each part starts at its `# TODO n:` line and ends at its
`# (end of TODO n)` line.

For each module, the mentor opens the file on the big screen and explains it, stopping at
each TODO part. You follow along in your own copy: **the code is already there, so you don't
type it.** You run the check, change one thing, and save to GitHub. When all four work, you
put your app live on the internet.

|File|What it is|What you do with it|
|-|-|-|
|`reader.py` · `researcher.py` · `matcher.py` · `planner.py`|The four modules: the agent's steps|Follow the 3 to 5 TODO parts in each with the mentor, then change one thing|
|`graph.py`|Joins your four modules into one agent (LangGraph)|Read it with the mentor|
|`app.py`|The screen, with your name on it|Run it|
|`check.py`|Tells you when a module works, and what to fix when it doesn't|Run it after each module|

\---

## 0\. Before you start (do this at home)

1. Install **Python 3.12** from python.org (not "the latest"). On Windows, tick
**"Add python.exe to PATH"** on the first screen.
2. Install **VS Code** (code.visualstudio.com) and **Git** (git-scm.com).
3. Make four free accounts (no card needed for any of them):

   * **GitHub**: github.com
   * **Groq** (the AI): console.groq.com → API Keys → Create API Key. Copy it (starts with `gsk\\\_`).
It's **Groq**, with a q. Not Grok.
   * **Tavily** (web search): tavily.com → sign up → copy your API key (starts with `tvly-`).
   * **Streamlit** (hosting): share.streamlit.io → "Continue with GitHub".
4. Unzip the kit from the workshop email: right-click `Intellea\\\_student\\\_kit.zip` →
**Extract All**. You get a folder called `career-prep-agent`. Move it somewhere easy, like
Documents. (Mac: double-click the zip.)
5. In VS Code: **File → Open Folder** → choose the `career-prep-agent` folder (the one with
`app.py` inside) → **Open**. If VS Code asks "Do you trust the authors?", click **Yes**.
6. In VS Code, open a terminal: **Terminal → New Terminal**. Then, in the terminal panel, click
the small **˅** next to **+** and choose **Command Prompt**. (Mac: the normal terminal is fine.)
7. Make your **venv**, switch it on, and install the libraries into it. Type one line at a time:

```
   py -3.12 -m venv .venv
   .venv\\\\Scripts\\\\activate
   python -m pip install -r requirements.txt
   ```

After the second line, **(.venv)** appears at the start of the line: your venv is on. If
VS Code asks to select the new environment for the workspace, click **Yes**. The install
downloads about 300 MB the first time.
Type `.venv` **with a v**: `.env` is a different thing, your settings file (step 8).
`py` is not recognised? Type `python --version`: if it says 3.12, use `python -m venv .venv`.

> \\\*\\\*Why a venv?\\\*\\\* A venv (virtual environment) is a private Python for one project. This
   > project's libraries go into its `.venv` folder, at the exact versions it was tested with,
   > so they can't break your other Python projects, and those can't break this one.
   > `.gitignore` keeps `.venv` off GitHub: anyone can rebuild it from `requirements.txt`.
   > Real Python projects are set up this way.

8. Copy `.env.example` to a new file called `.env` and fill in your name and both keys:

```
   MY\\\_NAME=Priya
   GROQ\\\_API\\\_KEY=gsk\\\_...
   GROQ\\\_MODEL=openai/gpt-oss-120b
   TAVILY\\\_API\\\_KEY=tvly-...
   ```

In Command Prompt: `copy .env.example .env` (Mac: `cp .env.example .env`). Each line already
has its name and `=`: paste only your key after the `=`, and leave the `GROQ\\\_MODEL` line as it is.

9. Save your resume in the same folder as **`my\\\_resume.pdf`** (it never goes to GitHub).
10. Run the setup check:

```
   python check.py setup
   ```

All green, "Your venv is on" and "🎉 Ready!"? Send a screenshot to the workshop WhatsApp group.

11. Put your project on GitHub. First tell Git who you are (once per laptop, with your own
name and the email of your GitHub account):

&#x20;   `git config --global user.name "Priya Sharma" git config --global user.email "priya@example.com"`

&#x20;   Then in VS Code: \*\*Source Control\*\* (Ctrl+Shift+G) → \*\*Publish to GitHub\*\* → sign in to

GitHub if it asks → choose **Publish to GitHub public repository** → name it
`career-prep-agent`. When it asks which files to include, keep them all ticked: `.env` and
`my\\\_resume.pdf` aren't in the list, because `.gitignore` keeps them off GitHub. Open the
link it shows: your project is on GitHub.

**Every time you open a new terminal**, switch your venv on first: `.venv\\\\Scripts\\\\activate`
(in a Command Prompt terminal), and look for **(.venv)**. Without it, the check says
"Your venv is off".

**On a Mac**, make the venv with `python3.12 -m venv .venv` and switch it on with
`source .venv/bin/activate`. After that, type `python` like everyone else.

**Did the setup before, without a venv?** It still works. To switch to a venv (the right way):
do step 7 in your `career-prep-agent` folder, then run `python check.py setup` again. The
install is usually quicker the second time.

### If Windows blocks a library

If `python check.py setup` or the app says **"Windows is blocking a library"**, your laptop
has Windows 11's *Smart App Control* switched on, and it refuses to load some Python
libraries. Your code is fine. Use **GitHub Codespaces**: VS Code and Python in your browser,
running on GitHub's computers. It's free and there's nothing to install.

1. Open your `career-prep-agent` repo on github.com → green **Code** button → **Codespaces**
tab → **Create codespace on main**. (Not on GitHub yet? Do step 11 above first: publishing
works even when Windows blocks the libraries.)
2. Wait 3 to 5 minutes while it installs everything for you.
3. Open `.env` in the file list (it's made for you) and fill in your name and both keys.
Drag your resume into the file list and name it `my\\\_resume.pdf`.
4. In the terminal at the bottom, run `python check.py setup`. Every command in this guide
works the same way here. Skip the venv: Codespaces has installed everything for you.
5. To open the app, run `python -m streamlit run app.py`. A new browser tab opens. If it
doesn't, go to the **Ports** tab and open port 8501.
6. Save your work with the **Source Control** panel: Commit, then Sync Changes.

The free plan gives you 60 hours a month. When you're done for the day, stop the codespace at
github.com/codespaces (… → Stop codespace).

\---

## The Build Loop (the same six steps for every module)

1. **Read the card**: what goes in, what comes out, and the TODO parts.
2. **Follow along**: the mentor opens the file on the big screen and explains it from top to
bottom, stopping at each TODO part. Open the same file and find the same part: **Ctrl+F**,
then `TODO`. The code is already there, so you don't type it.
3. **Run the check**: `python check.py <module>`.
Red? Read the message: it says what to fix. If you changed the file, compare the line it
names with the mentor's screen. Still red? Use the **Fix my error** prompt below. Two tries,
then put up your **red sticky note**.
4. **Explain it**: answer the card's question to your neighbour, in your own words.
Can't yet? Use the **Explain my code** prompt, then try again.
5. **Change it**: do the card's *Change it*, run the check again, and see what changed.
6. **Save to GitHub**: `git add <file>` then `git commit -m "Module N: <name>"`
(or use the Source Control panel in VS Code).

**Lost your place?** Press **Ctrl+F** and type the number the mentor says, like `TODO 3`.
**Broke the file while changing it?** Press **Ctrl+Z** until it's back, then save (**Ctrl+S**).
Still stuck? Put up your red sticky note: a mentor will come.

### Tips for reading and changing the code

* **Find the TODO parts**: press **Ctrl+F** and type `# TODO`. Press **Enter** to jump to the
next one. The code between `# TODO n:` and `# (end of TODO n)` is the part being explained.
* **Keep the TODO comments.** The mentor says "TODO 3" and you know where to look.
* A **prompt can run over several lines** inside `( )`: Python joins the pieces of text.
* **When you change code, every character counts**: capitals (`PdfReader`, not `PDFReader`),
brackets `( ) \\\[ ] { }`, quotes, commas, and the `:` at the end of `def`, `for`, `if` and
`class` lines. Lines inside a function start with 4 spaces.
* A **red wavy line** under your code in VS Code usually means a typo on that line.
* A **white dot** on the file's tab means it isn't saved. Ctrl+S.
* Text too small on the big screen? Ask! In your own VS Code, **Ctrl +** and **Ctrl −** zoom.

### Prompts for any AI (ChatGPT, Claude or Gemini)

Copy the whole box, then replace the parts in `<angle brackets>`.

**Fix my error**

```
I'm a beginner at a Python workshop. The file below was complete and worked. I changed
something in it, and now   python check.py <module name>   shows a red message.
Find my mistake.

Answer in this format:
1. The line number, the line as it is now, and the line as it should be.
2. One simple sentence on why it broke.

Rules: don't rewrite the whole file. Don't change the function names, the comments or
the libraries. If there is more than one mistake, list each one the same way.
The "# TODO n:" comments only mark the parts my mentor explains: nothing is missing there.

THE RED MESSAGE:
<paste the whole red message from the terminal>

MY FILE, <file name, like reader.py>:
<paste your whole file>
```

**Explain my code**

```
I'm a complete beginner. My mentor explained this Python file at a workshop, and I want to
really understand it. Explain it block by block, using the comments in the file as the headings.
For each block: what it does in two or three simple sentences, and why the agent needs it.
No jargon without a one-line explanation. Then ask me 3 short questions to check that I
understood, and put the answers at the very end.

MY FILE:
<paste your whole file>
```

\---

## Module 1 · Reader: "Read my resume"

|||
|-|-|
|**Goal**|Get the name, the skills and the lines out of your resume|
|**File**|`reader.py`: 4 TODO parts to follow|
|**Function**|`def read\\\_resume(pdf\\\_path):`|
|**In**|`"my\\\_resume.pdf"`|
|**Out**|`{"name": "Priya Sharma", "skills": \\\["Python", "SQL", ...], "lines": \\\["Built a Flask API ...", ...]}`|
|**Tools**|pypdf (reads the PDF) + Groq through LangChain (finds the name and the skills)|
|**Check**|`python check.py reader`|

**The TODO parts** (the mentor explains each one)

|TODO|The code|What it does|
|-|-|-|
|1|the `name` and `skills` fields of `class ResumeInfo`|The form the AI must fill in: a name, and a list of skills|
|2|`llm = ChatGroq(...)`|Makes the AI: the model from `.env`, temperature 0 so it answers the same way every time|
|3|`prompt = (...)`|Your instructions to the AI, then the first 6000 characters of the resume|
|4|`info = llm.with\\\_structured\\\_output(ResumeInfo, ...).invoke(prompt)`|Asks the AI, and gets the form back filled in, not free text|

**The rest of the file**: the imports and `load\\\_dotenv()`, reading the PDF with
pypdf, keeping the lines for Module 3, and the return.

**Explain it:** What does the AI do that pypdf can't? Why do we keep the lines?

**Change it:** in TODO 3, add a sentence to the prompt, like
*"Count tools such as Git and VS Code as skills."* Run the check again: what changed?

\---

## Module 2 · Researcher: "Research the company"

|||
|-|-|
|**Goal**|Find what the company wants for this role, from today's web|
|**File**|`researcher.py`: 4 TODO parts to follow|
|**Function**|`def research\\\_company(company, role, wider=False):`|
|**In**|`"Zoho", "Software Developer"`|
|**Out**|`{"skills": \\\[{"skill": "Python", "importance": "must", "source": "https://..."}, ... up to 8], "sources": \\\["https://...", ...]}`|
|**Tools**|Tavily (web search) + Groq (reads the pages)|
|**Check**|`python check.py researcher` or with your dream company: `python check.py researcher "Infosys" "Data Analyst"`|

**The TODO parts** (the mentor explains each one)

|TODO|The code|What it does|
|-|-|-|
|1|the `skill`, `importance` and `source` fields of `class Skill`|Each skill: its name, `"must"` or `"nice"` (a `Literal` allows only those two words), and the page it came from|
|2|`queries = \\\[...]`|Three web searches: the job's skills, interview experiences, the hiring process|
|3|`prompt = (...)`|Only skills the pages mention, none invented, `must` or `nice`, each with its URL|
|4|`result = llm.with\\\_structured\\\_output(SkillList, ...).invoke(prompt)`|The AI's answer: up to 8 `Skill` forms|

**The rest of the file**: the imports, `class SkillList`, the one wider search for the agent's second try,
the Tavily loop (3 pages a search), putting the pages together, the `llm` line (the same as
Module 1), and the return.

**Explain it:** Why three searches? Why tell the AI "only skills the pages mention"? What is
`wider` for?

**Change it:** run the check with your own dream company and role. Then open one of the
source links it prints: is that skill really on the page?

**Good to know:** for Zoho, the web is full of "Zoho developer" jobs at other firms, which
build on Zoho's products. So you may see skills like "Zoho Creator" or "Deluge". That is
not a bug in your code: the AI lists what the pages say. Open the sources and see.

\---

## Module 3 · Matcher: "Match my skills"

|||
|-|-|
|**Goal**|Find the resume line that proves each skill, then calculate the score|
|**File**|`matcher.py`: 5 TODO parts to follow|
|**Functions**|`def match\\\_skills(resume\\\_lines, needed):` and `def match\\\_score(matches):`|
|**In**|your resume lines (Module 1) + the needed skills (Module 2)|
|**Out**|`\\\[{"skill": "Python", "importance": "must", "level": "strong", "proof": "Built a Flask API ..."}, ...]` and a score like `54`|
|**Tools**|ChromaDB (searches the resume by meaning) + Groq (judges the proof) + plain Python (the score)|
|**Check**|`python check.py matcher`|

**The score formula** (plain Python, no AI):

|Weight||Points||
|-|-|-|-|
|must-have|2|strong (used in a project, internship or job)|1|
|nice-to-have|1|partial (only listed, or coursework)|0.5|
|||missing|0|

`score = round(sum(weight × points) ÷ sum(weights) × 100)`. Priya's example: 6.5 ÷ 12 → **54**.

**The TODO parts** (the mentor explains each one)

|TODO|The code|What it does|
|-|-|-|
|1|`WEIGHT = {...}` and `POINTS = {...}`|The score rules above, as two small dictionaries|
|2|`found = collection.query(...)`|ChromaDB finds the 2 resume lines closest in meaning: "Python" finds "Built a Flask API"|
|3|`prompt = (...)`|Strong, partial or missing for each skill, the exact proof line, skill names kept as written|
|4|`result = llm.with\\\_structured\\\_output(Judgements, ...).invoke(prompt)`|One AI call judges every skill|
|5|the score maths in `match\\\_score`|Plain Python: weight × points, as a percentage. The AI never makes up the number|

**The rest of the file**: the imports, `class Judgement`, putting the resume lines into ChromaDB, the `llm`
line, and lining the answers up with the skills (anything the AI skipped counts as missing).

**Explain it:** What does ChromaDB do here? Who decides the level, and who calculates the
score? Why don't we ask the AI for the score?

**Change it:** in TODO 1, make must-haves count 3 instead of 2. Run the check: it
goes red and tells you Priya should score 54. The check guards the formula on the card. Put it
back to 2 and run again: green.

\---

## Module 4 · Planner: "Write my plan"

|||
|-|-|
|**Goal**|Turn the gaps into a 7-day plan, 5 interview questions and a recruiter message|
|**File**|`planner.py`: 3 TODO parts to follow|
|**Function**|`def make\\\_plan(name, company, role, matches, score):`|
|**In**|your name, the company, the role, the matches (Module 3), the score|
|**Out**|`{"plan": \\\["Day 1: ...", ... 7], "questions": \\\[{"q": "...", "why": "..."}, ... 5], "message": "Hi, I'm Priya ..."}`|
|**Tools**|Groq (one call)|
|**Check**|`python check.py planner`|

**The TODO parts** (the mentor explains each one)

|TODO|The code|What it does|
|-|-|-|
|1|the `plan`, `questions` and `message` fields of `class Plan`|The whole report as one form: 7 days, 5 questions, 1 message|
|2|`prompt = (...)`|Who you are, the score, each skill's level and proof, then three numbered asks|
|3|`result = llm.with\\\_structured\\\_output(Plan, ...).invoke(prompt)`|One AI call fills in the whole form|

**The rest of the file**: the imports, `class Question`, one line per skill for the prompt, the `llm` line,
and the return.

**Explain it:** Which words in the prompt make the plan focus on your gaps? Why one AI call
instead of three?

**Change it:** in TODO 2, add a line to the prompt, like *"Write the plan like a strict
senior engineer."* Run the check again and compare the plan.

\---

## Assemble: your agent comes alive

`graph.py` is already in your repo: **you don't type it.** Open it and read it with the
mentor. It is the flowchart from the slides, written in code with LangGraph.

|Block in graph.py|What it does|
|-|-|
|1. The agent's memory|`AgentState`: everything the steps read and write (the resume, the research, the matches, the report)|
|2. One node per module|Four small functions that call **your** four modules and add their results to the memory|
|3. The agent's one decision|`enough\\\_skills`: fewer than 5 skills found, and only one try so far? Search again, wider|
|4. Draw the flowchart in code|The steps in order: reader → researcher (maybe again) → matcher → planner → end|

Then check everything and open the app:

```
python check.py all
python -m streamlit run app.py
```

`5 of 5 pass`? The app opens in your browser with your name on it, and the **Run my agent**
button is ready. Upload your resume, type your dream company and role, and click
**Run my agent**.
To stop the app, press **Ctrl+C** in the terminal.

\---

## Ship it: put your app on the internet

1. Save everything to GitHub: `git add .`, `git commit -m "My agent works"`, `git push`
(or **Sync Changes** in VS Code's Source Control panel).
2. Go to **share.streamlit.io** → **Create app** → deploy from GitHub.
3. Repository: `<your-github-name>/career-prep-agent` · Branch: `main` · Main file: `app.py`.
App URL: choose something like `priya-career-agent`.
4. **Advanced settings**: Python version **3.12**. In **Secrets**, paste (with your values):

```
   MY\\\_NAME = "Priya"
   GROQ\\\_API\\\_KEY = "gsk\\\_..."
   GROQ\\\_MODEL = "openai/gpt-oss-120b"
   TAVILY\\\_API\\\_KEY = "tvly-..."
   ```

5. Click **Deploy**. It takes 3 to 5 minutes the first time. Then open your link on your phone.

**While it builds, make it yours:** change the colours in `.streamlit/config.toml`, edit
the README (your name, your live link, a screenshot), and add your own touch to the prompts.

\---

## Put it on your resume

> \\\*\\\*AI Career Prep Agent\\\*\\\* | LangGraph, Groq, Tavily, ChromaDB, Streamlit | Live · GitHub
> - Built a 4-step LangGraph agent that researches a target company on the web, checks a
>   resume against the role's required skills, and writes a 7-day prep plan with likely
>   interview questions.
> - Used ChromaDB vector search to find the resume line that proves each skill; added a
>   retry loop that searches again when results are thin.
> - Deployed on Streamlit Community Cloud with keys kept in secrets and uploaded resumes
>   never stored.

Be ready to explain every block: the TODO parts are the ones an interviewer will ask about.
Add your own feature in the Level-up week, so part of the app is your own work. Post a 30-second
screen recording on LinkedIn and tag Intellea and IET.

\---

## Stuck? Quick fixes

|You see|Do this|
|-|-|
|`python` is not recognised|Reinstall Python 3.12 with "Add python.exe to PATH" ticked, or type `py` instead of `python`|
|`Your venv is off`, or `No module named ...` (streamlit, dotenv …)|This terminal isn't using your venv: run `.venv\\\\Scripts\\\\activate` (Mac: `source .venv/bin/activate`) and look for **(.venv)**|
|`Your .env is a folder`|The venv was made as `.env` instead of `.venv`: the check prints the fix, one line at a time|
|`The GROQ\\\_MODEL line says GROQ\\\_MODEL= twice`|Open `.env` and keep the name once: `GROQ\\\_MODEL=openai/gpt-oss-120b`|
|`running scripts is disabled on this system`|That terminal is PowerShell: open a **Command Prompt** one (the **˅** next to **+**), then `.venv\\\\Scripts\\\\activate`|
|`the block under line N is empty`|The code there was deleted: press Ctrl+Z until it's back, then save (Ctrl+S)|
|`has a typing mistake on line N`|Look at line N and the line above it: a missing `:` `)` `]` `}` or quote, or the 4 spaces at the start|
|`has no function called ...`|The `def` line was changed: put it back exactly as on the card|
|`NameError: name '...' is not defined`|That name is spelt differently from where it was made (capitals count)|
|`an import line: cannot import name ...` or `isn't installed`|Check the spelling and capitals of that import line|
|A key is wrong (401)|Check `.env`: no spaces, no quotes, the whole key|
|The free AI limit was hit (429)|Wait one minute. Still? Set `GROQ\\\_MODEL=openai/gpt-oss-20b` in `.env`|
|"today's free AI requests … are used up" (429, per day)|Each model gives about 100 requests a day (one full run uses 4 or 5). Set `GROQ\\\_MODEL=openai/gpt-oss-20b` in `.env`: it has its own 100|
|Anything else red|Undo your last change (Ctrl+Z) and save. Still red? Use the **Fix my error** prompt. Two tries, then the red sticky note|

\---

## After today: the Level-up week

Add **one feature of your own** within 7 days, push it, and post your live link on
LinkedIn. Ideas: paste a job description instead of searching · compare two companies ·
download the report as a PDF · rewrite your resume points for the gaps · a mock interview
that scores your answers · output in Tamil or Hindi · expose your agent as an MCP server
(`bonus/mcp\\\_server.py`). When you ask an AI for help with your feature, paste
`CONTEXT\\\_PACK.md` under your request: it tells the AI which libraries you use and how.

