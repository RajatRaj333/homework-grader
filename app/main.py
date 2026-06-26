"""FastAPI app — homework grading via a LangGraph multi-agent pipeline.

Endpoints:
  GET  /                 health check
  GET  /assignments      list the hardcoded sample assignments
  POST /grade            upload a homework photo -> clean JSON result
"""

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.agents.ocr_agent import active_engine
from app.assignments import get_assignment, list_assignments
from app.graph import homework_graph
from app.schemas import AssignmentInfo, GradeResponse

app = FastAPI(
    title="Homework Grader",
    description="Upload a photo of homework. Agent 1 (OCR) reads it, "
    "Agent 2 grades it against a hardcoded answer key. Built with "
    "FastAPI + LangGraph.",
    version="1.0.0",
)

_ALLOWED_CONTENT = {"image/jpeg", "image/png", "image/jpg", "image/webp", "image/bmp"}


@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "homework-grader",
        "ocr_engine": active_engine(),  # "gemini" (accurate) or "tesseract" (fallback)
    }


@app.get("/assignments", response_model=list[AssignmentInfo])
def assignments():
    """List the sample assignments you can grade against."""
    return list_assignments()


@app.post("/grade", response_model=GradeResponse)
async def grade_homework(
    assignment_id: str = Form(..., description="One of the ids from /assignments"),
    file: UploadFile = File(..., description="Photo of the homework (jpg/png)"),
):
    """Run the upload through the OCR -> grading agent pipeline."""
    assignment = get_assignment(assignment_id)
    if assignment is None:
        valid = ", ".join(a["id"] for a in list_assignments())
        raise HTTPException(
            status_code=404,
            detail=f"Unknown assignment_id '{assignment_id}'. Valid ids: {valid}",
        )

    if file.content_type not in _ALLOWED_CONTENT:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{file.content_type}'. Upload an image.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Invoke the LangGraph pipeline.
    try:
        result = homework_graph.invoke(
            {
                "image_bytes": image_bytes,
                "assignment": assignment,
                "assignment_id": assignment_id,
            }
        )
    except ValueError as exc:  # bad image, etc.
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return GradeResponse(
        assignment_id=assignment_id,
        assignment_title=assignment["title"],
        extracted_text=result.get("extracted_text", ""),
        score=result["score"],
        correct=result["correct"],
        total=result["total"],
        feedback=result["feedback"],
        per_question=result["per_question"],
        detected_equations=result["detected_equations"],
    )
