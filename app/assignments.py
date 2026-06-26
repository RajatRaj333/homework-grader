"""Hardcoded sample assignments (answer keys).

Each assignment has an id, a title, and a list of questions. Every question
carries the expected answer. The grading agent compares the OCR'd text against
these keys.

To add a real assignment later, just append another entry here.
"""

ASSIGNMENTS = {
    "math_addition_01": {
        "title": "Addition Practice (Grade 1-2)",
        "type": "math",
        "questions": [
            {"q": "2 + 3", "answer": "5"},
            {"q": "4 + 1", "answer": "5"},
            {"q": "6 + 2", "answer": "8"},
            {"q": "7 + 3", "answer": "10"},
            {"q": "5 + 5", "answer": "10"},
        ],
    },
    "math_subtraction_01": {
        "title": "Subtraction Practice (Grade 2-3)",
        "type": "math",
        "questions": [
            {"q": "9 - 4", "answer": "5"},
            {"q": "8 - 2", "answer": "6"},
            {"q": "10 - 7", "answer": "3"},
            {"q": "6 - 1", "answer": "5"},
            {"q": "12 - 5", "answer": "7"},
        ],
    },
    "spelling_01": {
        "title": "Spelling Words (Grade 1-4)",
        "type": "text",
        "questions": [
            {"q": "word 1", "answer": "apple"},
            {"q": "word 2", "answer": "cat"},
            {"q": "word 3", "answer": "house"},
            {"q": "word 4", "answer": "school"},
            {"q": "word 5", "answer": "friend"},
        ],
    },
}


def get_assignment(assignment_id: str):
    """Return the assignment dict for an id, or None if it doesn't exist."""
    return ASSIGNMENTS.get(assignment_id)


def list_assignments():
    """Return a lightweight list of available assignments for the API."""
    return [
        {"id": aid, "title": a["title"], "type": a["type"], "num_questions": len(a["questions"])}
        for aid, a in ASSIGNMENTS.items()
    ]
