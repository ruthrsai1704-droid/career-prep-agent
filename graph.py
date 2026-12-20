"""
graph.py: connects your four modules into one agent, with LangGraph.

This file is given: you don't type it. Read it with the mentor: it is the flowchart
from the slides, written in code. It runs once your four modules are typed.

Check it:  python check.py graph
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from matcher import match_score, match_skills
from planner import make_plan
from reader import read_resume
from researcher import research_company


# 1. The agent's memory: everything the steps read and write
class AgentState(TypedDict, total=False):
    pdf_path: str
    company: str
    role: str
    resume: dict
    research: dict
    tries: int
    matches: list
    score: int
    report: dict


# 2. One node per module. Each takes the state and returns what it adds.
def reader_node(state):
    return {"resume": read_resume(state["pdf_path"])}


def researcher_node(state):
    tries = state.get("tries", 0)
    research = research_company(state["company"], state["role"], wider=tries > 0)
    return {"research": research, "tries": tries + 1}


def matcher_node(state):
    matches = match_skills(state["resume"]["lines"], state["research"]["skills"])
    return {"matches": matches, "score": match_score(matches)}


def planner_node(state):
    report = make_plan(state["resume"]["name"], state["company"], state["role"],
                       state["matches"], state["score"])
    return {"report": report}


# 3. The agent's one decision: search again (wider), or move on?
def enough_skills(state):
    if len(state["research"]["skills"]) < 5 and state["tries"] < 2:
        return "retry"
    return "ok"


# 4. Draw the flowchart in code
def build_agent():
    g = StateGraph(AgentState)
    g.add_node("reader", reader_node)
    g.add_node("researcher", researcher_node)
    g.add_node("matcher", matcher_node)
    g.add_node("planner", planner_node)

    g.add_edge(START, "reader")
    g.add_edge("reader", "researcher")
    g.add_conditional_edges("researcher", enough_skills,
                            {"retry": "researcher", "ok": "matcher"})
    g.add_edge("matcher", "planner")
    g.add_edge("planner", END)
    return g.compile()
