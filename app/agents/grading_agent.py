"""Grading Agent — scores the OCR'd text against an answer key.

Free / deterministic (no LLM). Two strategies, combined:

1. Answer-key match: for each expected answer, check whether it appears in the
   student's text (numbers matched exactly, words matched case-insensitively).
2. Auto-arithmetic check: find equations like "2 + 3 = 5" in the text and
   verify them mathematically, regardless of the answer key. This catches the
   common grade 1-4 calculation pages.

Returns a score (0-100), per-question results, and short human feedback.
"""

import re

_EQUATION_RE = re.compile(
    r"(\d+)\s*([+\-x*])\s*(\d+)\s*=\s*(\d+)", re.IGNORECASE
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _find_numbers(text: str):
    return re.findall(r"\d+", text)


def _check_arithmetic(text: str):
    """Verify every equation found in the text. Returns list of result dicts."""
    results = []
    for a, op, b, given in _EQUATION_RE.findall(text):
        a, b, given = int(a), int(b), int(given)
        if op in ("x", "*", "X"):
            correct = a * b
        elif op == "-":
            correct = a - b
        else:
            correct = a + b
        results.append(
            {
                "equation": f"{a} {op} {b} = {given}",
                "expected": str(correct),
                "is_correct": correct == given,
            }
        )
    return results


def _student_answer_for_math(text: str, question: str):
    """Find the student's written result for a specific math question.

    For question "2 + 3" we look for "2 + 3 = <number>" in the OCR text and
    return that <number>. This ties each question to its own equation line,
    instead of just checking whether the right number appears anywhere.
    Returns the student's answer string, or None if the equation wasn't found.
    """
    m = re.match(r"\s*(\d+)\s*([+\-x*])\s*(\d+)\s*", question, re.IGNORECASE)
    if not m:
        return None
    a, op, b = m.group(1), re.escape(m.group(2)), m.group(3)
    pattern = rf"{a}\s*{op}\s*{b}\s*=\s*(\d+)"
    found = re.search(pattern, text, re.IGNORECASE)
    return found.group(1) if found else None


def _check_answer_key(text: str, questions: list, qtype: str):
    """Match each expected answer against the student's text."""
    normalized = _normalize(text)
    results = []
    for item in questions:
        expected = str(item["answer"]).lower()
        if qtype == "math":
            # Match this question's own equation line, not a global number search.
            student = _student_answer_for_math(text, item["q"])
            found = student is not None and student == expected
        else:
            # text answer: whole-word, case-insensitive match
            student = expected if re.search(
                rf"\b{re.escape(expected)}\b", normalized
            ) else None
            found = student is not None
        results.append(
            {
                "question": item["q"],
                "expected": item["answer"],
                "student_answer": student,
                "is_correct": found,
            }
        )
    return results


def _build_feedback(score: int, correct: int, total: int, qtype: str) -> str:
    if score >= 90:
        tone = "Excellent work! Almost everything is correct. ⭐"
    elif score >= 70:
        tone = "Good job! A few small mistakes to review."
    elif score >= 50:
        tone = "Nice effort. Let's practice the ones that were missed."
    else:
        tone = "Keep practicing - you'll get there! Review the basics together."
    subject = "calculations" if qtype == "math" else "answers"
    return f"{correct} of {total} {subject} correct. {tone}"


def grade(extracted_text: str, assignment: dict):
    """Grade extracted text against an assignment. Returns a result dict."""
    questions = assignment["questions"]
    qtype = assignment["type"]

    key_results = _check_answer_key(extracted_text, questions, qtype)
    arithmetic_results = _check_arithmetic(extracted_text)

    total = len(key_results)
    correct = sum(1 for r in key_results if r["is_correct"])
    score = round((correct / total) * 100) if total else 0

    return {
        "score": score,
        "correct": correct,
        "total": total,
        "feedback": _build_feedback(score, correct, total, qtype),
        "per_question": key_results,
        "detected_equations": arithmetic_results,
    }
