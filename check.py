"""
check.py: tells you when your module works.

    python check.py setup          check your laptop, keys and libraries
    python check.py reader         Module 1 · Reader
    python check.py researcher     Module 2 · Researcher
    python check.py matcher        Module 3 · Matcher
    python check.py planner        Module 4 · Planner
    python check.py graph          the whole agent (graph.py is given)
    python check.py all            all of the above, in order

Your own company and role:  python check.py researcher "Infosys" "Data Analyst"
Your own resume: save it in this folder as my_resume.pdf. It is in .gitignore, so it
never goes to GitHub. Without it, the checks use sample/sample_resume.pdf.

You don't need to change this file.
"""
import ast
import importlib
import inspect
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path


# Windows 11 "Smart App Control" blocks meteorjson, a brand-new JSON library that LangSmith
# and LangGraph load in place of orjson. orjson does the same job and is trusted, so it
# stands in. Elsewhere meteorjson loads and this does nothing.
try:
    import meteorjson  # noqa: F401
except ImportError:
    try:
        import orjson
        sys.modules["meteorjson"] = orjson
    except ImportError:
        pass  # no libraries in this Python (not installed, or the venv is off): the checks below say so

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
os.system("")  # turns on colours in the Windows terminal
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

GREEN, RED, YELLOW, BOLD, DIM, END = "\033[92m", "\033[91m", "\033[93m", "\033[1m", "\033[2m", "\033[0m"


def ok(msg):
    print(f"  {GREEN}✅ {msg}{END}")


def warn(msg):
    print(f"  {YELLOW}⚠️  {msg}{END}")


def info(msg=""):
    print(f"     {msg}")


class Fail(Exception):
    """A check that did not pass. The message says what to do."""


def need(condition, message):
    if not condition:
        raise Fail(message)


# ---------------------------------------------------------------- sample data
# Priya is a made-up student. Her example appears on the slides and in the sample report.
SAMPLE_RESUME = HERE / "sample" / "sample_resume.pdf"
DEFAULT_COMPANY, DEFAULT_ROLE = "Zoho", "Software Developer"

SAMPLE_NEEDED = [
    {"skill": "Python", "importance": "must", "source": "sample"},
    {"skill": "SQL", "importance": "must", "source": "sample"},
    {"skill": "DSA", "importance": "must", "source": "sample"},
    {"skill": "System design", "importance": "must", "source": "sample"},
    {"skill": "Git", "importance": "nice", "source": "sample"},
    {"skill": "REST APIs", "importance": "nice", "source": "sample"},
    {"skill": "Docker", "importance": "nice", "source": "sample"},
    {"skill": "Cloud", "importance": "nice", "source": "sample"},
]
SAMPLE_MATCHES = [
    {"skill": "Python", "importance": "must", "level": "strong",
     "proof": "Built a Flask API for college event registrations"},
    {"skill": "SQL", "importance": "must", "level": "strong",
     "proof": "Designed the MySQL database for the hostel complaints portal"},
    {"skill": "DSA", "importance": "must", "level": "partial",
     "proof": "Core subjects: Data Structures, Algorithms, DBMS, Operating Systems"},
    {"skill": "System design", "importance": "must", "level": "missing", "proof": ""},
    {"skill": "Git", "importance": "nice", "level": "strong",
     "proof": "Managed the team's GitHub repo for the final-year project"},
    {"skill": "REST APIs", "importance": "nice", "level": "partial",
     "proof": "Web: Flask, HTML, CSS, JavaScript, REST"},
    {"skill": "Docker", "importance": "nice", "level": "missing", "proof": ""},
    {"skill": "Cloud", "importance": "nice", "level": "missing", "proof": ""},
]
SAMPLE_SCORE = 54  # (2 + 2 + 1 + 0 + 1 + 0.5 + 0 + 0) / 12 = 0.54


def resume_path():
    mine = HERE / "my_resume.pdf"
    if mine.exists():
        info(f"Using your resume: {BOLD}my_resume.pdf{END}")
        return str(mine)
    info(f"Using the sample resume (save yours here as {BOLD}my_resume.pdf{END} to use your own)")
    return str(SAMPLE_RESUME)


def resume_lines():
    from pypdf import PdfReader
    path = resume_path()
    text = "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return [line.strip() for line in text.splitlines() if len(line.strip()) > 3]


# ---------------------------------------------------------------- helpers
BLOCKED_HINT = ("👉 This is Windows 11's Smart App Control, not your code. Run the workshop in "
                "GitHub Codespaces instead (Python in your browser): see \"If Windows blocks a library\" "
                "in WORKSHOP.md, or ask a mentor.")


# The venv: a private Python for this project, in the .venv folder (WORKSHOP.md, step 7)
ACTIVATE = r".venv\Scripts\activate" if os.name == "nt" else "source .venv/bin/activate"


def venv_off():
    # True when this folder has a venv but this terminal isn't using it (Codespaces needs none)
    return sys.prefix == sys.base_prefix and (HERE / ".venv").exists() and not os.getenv("CODESPACES")


def windows_blocked(error):
    # Smart App Control (Windows 11) refuses to load some compiled Python libraries
    return "application control" in str(error).lower()


def env_folder_problem():
    # .env must be a file. A folder there is almost always a venv made with .env instead of .venv
    env = HERE / ".env"
    if not env.is_dir():
        return None
    if os.name == "nt":
        make, on, copy = "py -3.12 -m venv .venv", r".venv\Scripts\activate", "copy .env.example .env"
    else:
        make, on, copy = "python3.12 -m venv .venv", "source .venv/bin/activate", "cp .env.example .env"
    if (env / "pyvenv.cfg").exists():
        return ("Your .env is a folder, not your settings file: the venv was made as .env instead of "
                ".venv (with a v).\n     👉 Fix it:\n"
                f"        1. If the line starts with (.env), type  {BOLD}deactivate{END}\n"
                "        2. Delete the .env folder (VS Code's Explorer: right-click .env → Delete)\n"
                "        3. Then, one line at a time:\n"
                f"           {BOLD}{make}{END}\n           {BOLD}{on}{END}\n"
                f"           {BOLD}python -m pip install -r requirements.txt{END}\n           {BOLD}{copy}{END}\n"
                "        4. Fill in .env again (your name and keys) and run the check again.")
    return ("Your .env is a folder, but it must be a file. Delete the .env folder (VS Code's Explorer: "
            f"right-click .env → Delete), then:  {BOLD}{copy}{END}\n"
            "     Then fill in .env again (your name and keys) and run the check again.")


ENV_NAMES = ("MY_NAME", "GROQ_API_KEY", "GROQ_MODEL", "TAVILY_API_KEY")


def doubled_names():
    # A .env line with its name typed twice, like GROQ_MODEL=GROQ_MODEL=openai/gpt-oss-120b
    found = []
    for name in ENV_NAMES:
        inner = re.match(r"\s*([A-Za-z_]+)\s*=\s*(.*)", os.getenv(name, ""))
        if inner and inner.group(1).upper() in ENV_NAMES:
            # keys are never printed, only what they look like
            example = {"GROQ_API_KEY": "gsk_...", "TAVILY_API_KEY": "tvly-..."}.get(name, inner.group(2).strip())
            said = (f"{name}= twice" if inner.group(1).upper() == name else f"{inner.group(1).upper()}= inside it")
            found.append(f"The {name} line says {said}. Write it once:  {BOLD}{name}={example}{END}")
    return found


def explain_error(error):
    text = f"{type(error).__name__}: {error}"
    low = text.lower()
    frames = traceback.extract_tb(error.__traceback__)
    where = next((f"{Path(f.filename).name}, line {f.lineno}" for f in reversed(frames)
                  if Path(f.filename).resolve().parent == HERE and Path(f.filename).name != "check.py"), None)
    if windows_blocked(error):
        hint = BLOCKED_HINT[3:]
    elif "tool_use_failed" in low or "did not call a tool" in low:
        hint = ("The AI answered in plain text instead of filling your form. Check your "
                "with_structured_output(...) line: it needs method=\"json_schema\", strict=True, as on the mentor's screen.")
    elif "401" in low or "invalid api key" in low or "invalid_api_key" in low or "unauthorized" in low:
        hint = "A key is wrong. Check GROQ_API_KEY and TAVILY_API_KEY in your .env file (no spaces, no quotes)."
    elif ("429" in low or "rate limit" in low or "rate_limit" in low) and ("per day" in low or "rpd" in low):
        hint = ("This key has used today's free AI requests for this model (about 100 a day). Set "
                "GROQ_MODEL=openai/gpt-oss-20b in .env: it has its own 100 a day. Or ask a mentor.")
    elif "429" in low or "rate limit" in low or "rate_limit" in low:
        hint = ("The free AI limit was hit. Wait one minute and run again. If it keeps happening, "
                "set GROQ_MODEL=openai/gpt-oss-20b in .env (it has its own limit).")
    elif isinstance(error, KeyError) and any(k in low for k in ("groq", "tavily")):
        hint = "A setting is missing from .env. It needs MY_NAME, GROQ_API_KEY, GROQ_MODEL and TAVILY_API_KEY."
    elif "model" in low and any(k in low for k in ("not found", "decommissioned", "does not exist", "not exist")):
        hint = ("The Groq model name is wrong. In .env the line should read GROQ_MODEL=openai/gpt-oss-120b "
                "(GROQ_MODEL= only once). Still red? Ask a mentor for the current model.")
    elif any(k in low for k in ("connecterror", "connection", "timed out", "getaddrinfo", "timeout")):
        hint = "No internet. Check the Wi-Fi or your phone hotspot, then run again."
    elif isinstance(error, NameError):
        hint = (f"'{getattr(error, 'name', '') or 'a name'}' isn't known on that line: a spelling or capital letter that "
                "differs from where it was made, or a line not typed yet. Compare it with the mentor's screen.")
    elif isinstance(error, KeyError):
        hint = (f"The key {error} isn't in the data: check the spelling inside the quotes on that line "
                "against the mentor's screen.")
    elif isinstance(error, (AttributeError, TypeError)):
        hint = "A name or the number of inputs on that line differs from the mentor's screen. Compare it, word by word."
    else:
        hint = "Compare that line with the mentor's screen. Still red? Use the Fix prompt in WORKSHOP.md."
    place = f" in {where}" if where else ""
    return f"Your code stopped with an error{place}:\n       {text[:500]}\n     👉 {hint}"


# The first line of each function, exactly as on the mentor's screen
DEF_LINES = {
    "read_resume": "def read_resume(pdf_path):",
    "research_company": "def research_company(company, role, wider=False):",
    "match_skills": "def match_skills(resume_lines, needed):",
    "match_score": "def match_score(matches):",
    "make_plan": "def make_plan(name, company, role, matches, score):",
    "build_agent": "def build_agent():",
}
TYPED_MODULES = ("reader", "researcher", "matcher", "planner")


def todos_left(path):
    # The four module files hold  ...  where the student types the code of each "# TODO n:".
    # Returns [(TODO number, line), ...] for every  ...  still there. A file with a typing
    # mistake can't be read here: the import in load() then names the line.
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    rows, left = text.splitlines(), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value is Ellipsis:
            number = next((m.group(1) for row in reversed(rows[:node.lineno - 1])
                           if (m := re.search(r"#\s*TODO\s*(\d+)", row))), "?")
            left[number] = min(left.get(number, node.lineno), node.lineno)
    return sorted(left.items(), key=lambda item: item[1])


def unfinished_modules():
    return [f"{m}.py" for m in TYPED_MODULES if (HERE / f"{m}.py").exists() and todos_left(HERE / f"{m}.py")]


def load(module_name, functions):
    path = HERE / f"{module_name}.py"
    need(path.exists(), f"I can't find {module_name}.py. It belongs in this folder, next to check.py. "
                        f"Get it back from the student kit zip, or ask a mentor.")
    if module_name in TYPED_MODULES and todos_left(path):
        left = todos_left(path)
        raise Fail(f"{module_name}.py has {len(left)} TODO{'s' if len(left) > 1 else ''} still to do: "
                   + ", ".join(f"TODO {n} (line {line})" for n, line in left) + ".\n"
                   f"     👉 Type {'each one' if len(left) > 1 else 'it'} from the mentor's screen in place of its  ...  then save (Ctrl+S)\n"
                   f"        and run the check again.")
    if module_name == "graph" and unfinished_modules():
        left = unfinished_modules()
        raise Fail(f"graph.py runs your four modules. TODOs are still to do in: {', '.join(left)}.\n"
                   f"     👉 Finish them one by one, with the check for each:  python check.py {left[0][:-3]}")
    try:
        module = importlib.import_module(module_name)
    except SyntaxError as e:
        empty = re.search(r"expected an indented block after .* on line (\d+)", e.msg or "")
        if empty:  # the code of a block was deleted
            raise Fail(f"{Path(e.filename or path).name}: the block under line {empty.group(1)} is empty.\n"
                       f"     👉 The code there was deleted: press Ctrl+Z until it's back, then save (Ctrl+S).")
        raise Fail(f"{Path(e.filename or path).name} has a typing mistake on line {e.lineno}: {e.msg}.\n"
                   f"     👉 Compare line {e.lineno} (and the line above it) with the mentor's screen: brackets ( ) [ ] {{ }},\n"
                   f"        quotes, the colon at the end of def, for and if lines, and the 4 spaces at the start.")
    except ModuleNotFoundError as e:
        local = HERE / f"{e.name}.py"
        if e.name in TYPED_MODULES and not local.exists():
            raise Fail(f"{module_name}.py needs {e.name}.py, which is missing from this folder.")
        if venv_off():
            raise Fail(f"{module_name}.py imports '{e.name}', which this terminal can't find.\n"
                       f"     👉 Your venv is off. Run  {ACTIVATE}  (look for (.venv)), then the check again.")
        raise Fail(f"{module_name}.py imports '{e.name}', which isn't installed.\n"
                   f"     👉 Check the spelling of that import line against the mentor's screen.")
    except ImportError as e:
        if windows_blocked(e):  # "DLL load failed ... Application Control policy": not the student's code
            raise Fail(f"Windows is blocking a library that {module_name}.py uses.\n     {BLOCKED_HINT}")
        # "cannot import name X from Y": a module not typed yet, or a misspelt import
        if e.name in TYPED_MODULES:
            left = unfinished_modules()
            if left:
                raise Fail(f"{module_name}.py runs your four modules. TODOs are still to do in: {', '.join(left)}.")
            raise Fail(f"{module_name}.py can't find a function it needs in {e.name}.py.\n"
                       f"     👉 Run:  python check.py {e.name}")
        message = str(e).split(" (")[0]
        raise Fail(f"{module_name}.py, an import line: {message}.\n"
                   f"     👉 Check the spelling and capitals of that import line against the mentor's screen.")
    except Exception as e:
        raise Fail(explain_error(e))
    for name in functions:
        if not callable(getattr(module, name, None)):
            found = [n for n, v in vars(module).items()
                     if inspect.isfunction(v) and v.__module__ == module.__name__]
            raise Fail(f"{module_name}.py has no function called {name}(). "
                       f"I found: {', '.join(found) or 'no functions'}.\n"
                       f"     👉 The first line of the function must be exactly:  {DEF_LINES.get(name, name + '(...)')}")
    ok(f"{module_name}.py found, with " + ", ".join(f"{n}()" for n in functions))
    return module


def run(label, function, *args, **kwargs):
    info(f"{DIM}Running {label} ...{END}")
    start = time.time()
    try:
        result = function(*args, **kwargs)
    except Fail:
        raise
    except Exception as e:
        raise Fail(explain_error(e))
    info(f"{DIM}Finished in {time.time() - start:.1f} seconds{END}")
    return result


def is_list_of_str(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def celebrate(number, name, filename):
    print(f"\n  {GREEN}{BOLD}🎉 Module {number} · {name} works!{END}")
    info("Next: explain it to your neighbour, do the card's \"Change it\", then save your work:")
    info(f"{BOLD}git add {filename}{END}")
    info(f'{BOLD}git commit -m "Module {number}: {name}"{END}')


# ---------------------------------------------------------------- checks
def check_setup(*_):
    print(f"\n{BOLD}Setup check{END}")
    version = sys.version_info
    need(version >= (3, 10), f"You have Python {version.major}.{version.minor}. Install Python 3.12.")
    if (version.major, version.minor) in ((3, 10), (3, 11), (3, 12)):
        ok(f"Python {version.major}.{version.minor}")
    else:
        warn(f"Python {version.major}.{version.minor}: the workshop is tested on 3.12. If installs fail, use 3.12.")
    if sys.prefix != sys.base_prefix:
        ok("Your venv is on")
    elif venv_off():
        warn(f"Your venv is off in this terminal. Switch it on with  {ACTIVATE}  and look for (.venv).")
    elif not os.getenv("CODESPACES"):
        warn("No venv yet. It works without one, but a venv is the right way: WORKSHOP.md, step 7.")

    missing, blocked = [], []
    for lib, pip_name in [("pypdf", "pypdf"), ("langchain_groq", "langchain-groq"), ("langgraph", "langgraph"),
                          ("tavily", "tavily-python"), ("chromadb", "chromadb"), ("streamlit", "streamlit"),
                          ("dotenv", "python-dotenv"), ("pydantic", "pydantic")]:
        try:
            importlib.import_module(lib)
        except Exception as error:
            (blocked if windows_blocked(error) else missing).append(pip_name)
    need(not blocked, f"Windows is blocking a library ({', '.join(blocked)}).\n     {BLOCKED_HINT}")
    need(not missing, f"These libraries are missing: {', '.join(missing)}.\n"
                      + (f"     👉 Your venv is off. Run  {ACTIVATE}  then this check again." if venv_off() else
                         "     👉 Run:  python -m pip install -r requirements.txt"))
    ok("All libraries installed")

    need((HERE / ".env").exists(), "There is no .env file. Copy .env.example to a new file called .env "
                                   "and fill in your name and keys.")
    from dotenv import load_dotenv
    load_dotenv(HERE / ".env", override=True)
    empty = [k for k in ENV_NAMES if not os.getenv(k, "").strip() or "your_key" in os.getenv(k, "")]
    need(not empty, f"Fill these in your .env file: {', '.join(empty)}")
    doubled = doubled_names()
    need(not doubled, "Your .env has a name typed twice (fix it in .env, then save with Ctrl+S):\n     👉 "
         + "\n     👉 ".join(doubled))
    if not os.environ["GROQ_API_KEY"].strip().startswith("gsk_"):
        warn("GROQ_API_KEY usually starts with gsk_. Check you copied the whole key.")
    if not os.environ["TAVILY_API_KEY"].strip().startswith("tvly-"):
        warn("TAVILY_API_KEY usually starts with tvly-. Check you copied the whole key.")
    ok(f".env has your name ({os.environ['MY_NAME']}) and both keys")

    from langchain_groq import ChatGroq
    reply = run("a test question to Groq", lambda: ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0,
                                                            reasoning_effort="low", max_retries=4)
                .invoke("Reply with just the word OK").content)
    ok(f"Groq answered: {reply.strip()[:30]}")

    from tavily import TavilyClient
    found = run("a test web search on Tavily", lambda: TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
                .search("Python programming language", max_results=1)["results"])
    ok(f"Tavily searched the web ({len(found)} result)")

    import chromadb
    def chroma_test():
        client = chromadb.EphemeralClient()
        collection = client.create_collection(name="setup_check")
        collection.add(documents=["I built a Flask API"], ids=["1"])
        result = collection.query(query_texts=["Python web development"], n_results=1)
        client.delete_collection("setup_check")
        return result
    run("ChromaDB (the first time, this downloads an 80 MB model)", chroma_test)
    ok("ChromaDB works")

    if shutil.which("git"):
        ok("Git installed")
    else:
        warn("Git is not installed. Install it from git-scm.com before the workshop.")
    print(f"\n  {GREEN}{BOLD}🎉 Ready! Your app will be called: {os.environ['MY_NAME']}'s Career Prep Agent{END}")


def check_reader(*_):
    print(f"\n{BOLD}Module 1 · Reader{END}")
    module = load("reader", ["read_resume"])
    result = run("read_resume()", module.read_resume, resume_path())
    need(isinstance(result, dict), f"read_resume() must return a dict. It returned a {type(result).__name__}.")
    for key in ("name", "skills", "lines"):
        need(key in result, f'The dict is missing "{key}". It must have "name", "skills" and "lines".')
    need(isinstance(result["name"], str) and result["name"].strip(), '"name" must be text, like "Priya Sharma".')
    need(is_list_of_str(result["skills"]) and result["skills"], '"skills" must be a list of text, like ["Python", "SQL"].')
    need(is_list_of_str(result["lines"]) and result["lines"], '"lines" must be a list of the resume\'s lines (text).')
    ok("It returns name, skills and lines, as the card says")
    if len(result["skills"]) < 3:
        warn("Only a few skills found. Is your prompt asking for all technical skills?")
    info()
    info(f"Name:   {BOLD}{result['name']}{END}")
    info(f"Skills: {BOLD}{', '.join(result['skills'][:15])}{END}" + (" ..." if len(result["skills"]) > 15 else ""))
    info(f"Lines:  {len(result['lines'])} lines kept for Module 3")
    celebrate(1, "Reader", "reader.py")


def check_researcher(company=None, role=None, *_):
    company, role = company or DEFAULT_COMPANY, role or DEFAULT_ROLE
    print(f"\n{BOLD}Module 2 · Researcher{END}   ({company} · {role})")
    module = load("researcher", ["research_company"])
    need("wider" in inspect.signature(module.research_company).parameters,
         "research_company() needs a third input: wider=False. The agent uses it to search wider.\n"
         f"     👉 The first line of the function must be exactly:  {DEF_LINES['research_company']}")
    result = run("research_company()", module.research_company, company, role)
    need(isinstance(result, dict) and "skills" in result and "sources" in result,
         'research_company() must return a dict with "skills" and "sources".')
    skills = result["skills"]
    need(isinstance(skills, list), '"skills" must be a list.')
    need(skills, "No skills were found. Check your prompt asks for the skills the pages mention.")
    for s in skills:
        need(isinstance(s, dict) and {"skill", "importance", "source"} <= set(s),
             'Each skill must be a dict with "skill", "importance" and "source". '
             f"One of yours is: {str(s)[:120]}")
        need(s["importance"] in ("must", "nice"),
             f'"importance" must be "must" or "nice". "{s["skill"]}" has "{s["importance"]}".')
    need(is_list_of_str(result["sources"]), '"sources" must be a list of web links (text).')
    ok(f"It returns {len(skills)} skills, each with importance and source")
    if len(skills) > 8:
        warn("More than 8 skills. The card says up to 8: ask the AI to keep the top 8.")
    info()
    for s in skills:
        tag = f"{BOLD}MUST{END}" if s["importance"] == "must" else "nice"  # both 4 letters wide
        info(f"{tag}   {s['skill']}")
    info(f"{DIM}from {len(result['sources'])} web pages{END}")
    celebrate(2, "Researcher", "researcher.py")


def check_matcher(*_):
    print(f"\n{BOLD}Module 3 · Matcher{END}")
    module = load("matcher", ["match_skills", "match_score"])

    score = run("match_score() on Priya's example", module.match_score, SAMPLE_MATCHES)
    need(score == SAMPLE_SCORE,
         f"match_score() gave {score} for Priya's example. The card's formula gives {SAMPLE_SCORE}:\n"
         "       must = 2, nice = 1;  strong = 1, partial = 0.5, missing = 0;\n"
         "       score = round(sum(weight x points) / sum(weights) x 100)")
    try:
        empty = module.match_score([])
    except Exception:
        raise Fail("match_score([]) crashed. When there are no skills, it must return 0.")
    need(empty == 0, f"match_score([]) gave {empty}. When there are no skills, it must return 0.")
    ok(f"Your score formula is right: Priya scores {SAMPLE_SCORE}")

    lines = resume_lines()
    matches = run("match_skills() against a sample Zoho SDE skill list", module.match_skills, lines, SAMPLE_NEEDED)
    need(isinstance(matches, list), f"match_skills() must return a list. It returned a {type(matches).__name__}.")
    need(len(matches) == len(SAMPLE_NEEDED),
         f"match_skills() got {len(SAMPLE_NEEDED)} skills but returned {len(matches)}. Return one match per skill.")
    for m in matches:
        need(isinstance(m, dict) and {"skill", "importance", "level", "proof"} <= set(m),
             f'Each match must be a dict with "skill", "importance", "level" and "proof". One of yours is: {str(m)[:120]}')
        need(m["level"] in ("strong", "partial", "missing"),
             f'"level" must be "strong", "partial" or "missing". "{m["skill"]}" has "{m["level"]}".')
        need(isinstance(m["proof"], str), f'"proof" must be text ("" when missing). "{m["skill"]}" has {m["proof"]!r}.')
    ok("It returns a level and proof for every skill")
    info()
    marks = {"strong": f"{GREEN}strong {END}", "partial": f"{YELLOW}partial{END}", "missing": f"{RED}missing{END}"}
    for m in matches:
        proof = f'  "{m["proof"][:60]}"' if m["proof"] else ""
        info(f"{marks[m['level']]}  {m['skill']:<14}{DIM}{proof}{END}")
    info(f"\n     This resume scores {BOLD}{module.match_score(matches)}%{END} against the sample list.")
    celebrate(3, "Matcher", "matcher.py")


def check_planner(*_):
    print(f"\n{BOLD}Module 4 · Planner{END}")
    module = load("planner", ["make_plan"])
    name = os.getenv("MY_NAME", "Priya") or "Priya"
    result = run("make_plan() for Priya's example", module.make_plan,
                 name, DEFAULT_COMPANY, DEFAULT_ROLE, SAMPLE_MATCHES, SAMPLE_SCORE)
    need(isinstance(result, dict) and {"plan", "questions", "message"} <= set(result),
         'make_plan() must return a dict with "plan", "questions" and "message".')
    need(is_list_of_str(result["plan"]) and result["plan"], '"plan" must be a list of text, one line per day.')
    need(isinstance(result["questions"], list) and result["questions"], '"questions" must be a list.')
    for q in result["questions"]:
        need(isinstance(q, dict) and {"q", "why"} <= set(q),
             f'Each question must be a dict with "q" and "why". One of yours is: {str(q)[:120]}')
    need(isinstance(result["message"], str) and result["message"].strip(), '"message" must be text.')
    ok("It returns a plan, questions and a message")
    if len(result["plan"]) != 7:
        warn(f"The plan has {len(result['plan'])} days. The card says 7.")
    if len(result["questions"]) != 5:
        warn(f"There are {len(result['questions'])} questions. The card says 5.")
    info()
    for day in result["plan"]:
        info(day)
    info()
    for i, q in enumerate(result["questions"], 1):
        info(f"{BOLD}Q{i}. {q['q']}{END}")
    info()
    info(f"{DIM}{result['message']}{END}")
    celebrate(4, "Planner", "planner.py")


def check_graph(company=None, role=None, *_):
    company, role = company or DEFAULT_COMPANY, role or DEFAULT_ROLE
    print(f"\n{BOLD}The whole agent (graph.py){END}   ({company} · {role})")
    module = load("graph", ["build_agent"])
    agent = run("build_agent()", module.build_agent)
    need(hasattr(agent, "stream"), "build_agent() must return the compiled graph: end it with  return g.compile()")
    ok("The graph compiles")
    state = {"pdf_path": resume_path(), "company": company, "role": role}
    info(f"{DIM}Running the whole agent. Watch each step finish:{END}")
    start = time.time()
    try:
        for update in agent.stream(state, stream_mode="updates"):
            for node, change in update.items():
                state.update(change or {})
                ok(f"{node} finished")
    except Exception as e:
        raise Fail(explain_error(e))
    need("report" in state and "score" in state,
         "The agent finished without a score or a report. Check the edges: reader → researcher → matcher → planner → END.")
    info(f"{DIM}All four steps in {time.time() - start:.0f} seconds{END}")
    info()
    info(f"Match score for {company}: {BOLD}{state['score']}%{END}")
    info(f"First day of the plan: {state['report']['plan'][0] if state['report'].get('plan') else ''}")
    print(f"\n  {GREEN}{BOLD}🎉 Your agent works from start to finish!{END}")
    info(f"Now open the app:  {BOLD}python -m streamlit run app.py{END}")


CHECKS = {
    "setup": check_setup, "reader": check_reader, "researcher": check_researcher,
    "matcher": check_matcher, "planner": check_planner, "graph": check_graph,
}


def main():
    folder = env_folder_problem()  # first: a venv made as .env also breaks the library checks
    if folder:
        print(f"\n  {RED}❌ {folder}{END}")
        sys.exit(1)
    try:
        from dotenv import load_dotenv
    except ImportError:  # this Python has none of the libraries: say why, not a traceback
        print(f"\n  {RED}❌ This Python has none of the workshop's libraries.{END}")
        if venv_off():
            print(f"     👉 Your venv is off. Run  {BOLD}{ACTIVATE}{END}  (look for (.venv)), then the check again.")
        elif sys.prefix != sys.base_prefix:
            print("     👉 Install them into your venv:  python -m pip install -r requirements.txt")
        else:
            print("     👉 Make your venv and install the libraries into it: WORKSHOP.md, step 7.")
        sys.exit(1)
    load_dotenv(HERE / ".env")
    args = sys.argv[1:]
    target = args[0].lower() if args else ""
    if target == "all":
        names = [n for n in ("reader", "researcher", "matcher", "planner", "graph") if (HERE / f"{n}.py").exists()]
        passed = 0
        for name in names:
            try:
                CHECKS[name]()
                passed += 1
            except Fail as f:
                print(f"  {RED}❌ {f}{END}")
        print(f"\n{BOLD}{passed} of {len(names)} pass.{END}")
        sys.exit(0 if passed == len(names) else 1)
    if target not in CHECKS:
        print(__doc__)
        sys.exit(1)
    try:
        CHECKS[target](*args[1:])
    except Fail as f:
        print(f"  {RED}❌ {f}{END}")
        info()
        info("Fix it (the mentor's screen, or the Fix prompt in WORKSHOP.md), then run the check again.")
        info("Still red? Put up your red sticky note: a mentor will come.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(1)


if __name__ == "__main__":
    main()
