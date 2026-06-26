"""LangGraph wiring — the multi-agent pipeline.

State flows through two nodes:

    START -> ocr_node -> grading_node -> END

`ocr_node` (Agent 1) fills `extracted_text`.
`grading_node` (Agent 2) reads `extracted_text` + `assignment` and fills the
score / feedback fields.

Keeping the graph tiny and explicit makes it easy to insert more agents later
(e.g. a "handwriting cleanup" agent between OCR and grading).
"""

from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents import grading_agent, ocr_agent


class HomeworkState(TypedDict, total=False):
    # inputs
    image_bytes: bytes
    assignment: dict
    assignment_id: str
    # produced by agent 1
    extracted_text: str
    # produced by agent 2
    score: int
    correct: int
    total: int
    feedback: str
    per_question: list
    detected_equations: list
    error: Optional[str]


def ocr_node(state: HomeworkState) -> HomeworkState:
    """Agent 1: OCR the uploaded image."""
    text = ocr_agent.extract_text(state["image_bytes"])
    return {"extracted_text": text}


def grading_node(state: HomeworkState) -> HomeworkState:
    """Agent 2: grade the extracted text against the answer key."""
    result = grading_agent.grade(state["extracted_text"], state["assignment"])
    return result


def build_graph():
    """Compile and return the LangGraph app (built once, reused per request)."""
    graph = StateGraph(HomeworkState)
    graph.add_node("ocr", ocr_node)
    graph.add_node("grading", grading_node)
    graph.add_edge(START, "ocr")
    graph.add_edge("ocr", "grading")
    graph.add_edge("grading", END)
    return graph.compile()


# Compiled once at import time.
homework_graph = build_graph()
