"""Pydantic response models — so the JSON shape is documented in /docs."""

from typing import List, Optional

from pydantic import BaseModel


class QuestionResult(BaseModel):
    question: str
    expected: str
    student_answer: Optional[str] = None
    is_correct: bool


class EquationResult(BaseModel):
    equation: str
    expected: str
    is_correct: bool


class GradeResponse(BaseModel):
    assignment_id: str
    assignment_title: str
    extracted_text: str
    score: int
    correct: int
    total: int
    feedback: str
    per_question: List[QuestionResult]
    detected_equations: List[EquationResult]


class AssignmentInfo(BaseModel):
    id: str
    title: str
    type: str
    num_questions: int


class ErrorResponse(BaseModel):
    detail: str
