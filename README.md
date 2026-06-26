# Homework Grader 📝

Upload a photo of a kid's homework and get back a score + short feedback as
clean JSON. Built with **FastAPI + LangGraph (multi-agent)** and packaged with
**Docker**.

Designed for grade 1–4 calculation and simple text pages.

## How it works

```
        ┌─────────────────────────────────────────────┐
Upload  │            LangGraph pipeline                 │   JSON
photo ─► │  Agent 1: OCR  ──►  Agent 2: Grader          │ ─► result
        │  (Tesseract)        (answer key + math check) │
        └─────────────────────────────────────────────┘
```

- **Agent 1 — OCR** (`app/agents/ocr_agent.py`): preprocesses the image and runs
  Tesseract to extract text.
- **Agent 2 — Grader** (`app/agents/grading_agent.py`): compares the text against
  a hardcoded answer key **and** auto-verifies any arithmetic equations it finds
  (e.g. `2 + 3 = 5` ✓). Produces a 0–100 score + short feedback.
- The two agents are wired together as nodes in a **LangGraph** state graph
  (`app/graph.py`).

## Sample assignments (hardcoded)

Listed at `GET /assignments`:

| id                    | title                          |
|-----------------------|--------------------------------|
| `math_addition_01`    | Addition Practice (Grade 1-2)  |
| `math_subtraction_01` | Subtraction Practice (Grade 2-3) |
| `spelling_01`         | Spelling Words (Grade 1-4)     |

## Run with Docker (recommended)

```bash
docker compose up --build
```

Then open **http://localhost:8000/docs** for the interactive Swagger UI.

## Run locally (without Docker)

Requires Tesseract installed on your machine
(`tesseract --version` should work).

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Try it

```bash
# list assignments
curl http://localhost:8000/assignments

# grade a homework photo
curl -X POST http://localhost:8000/grade \
  -F "assignment_id=math_addition_01" \
  -F "file=@my_homework.jpg"
```

### Example response

```json
{
  "assignment_id": "math_addition_01",
  "assignment_title": "Addition Practice (Grade 1-2)",
  "extracted_text": "2 + 3 = 5\n4 + 1 = 5\n6 + 2 = 8",
  "score": 100,
  "correct": 5,
  "total": 5,
  "feedback": "5 of 5 calculations correct. Excellent work! ⭐",
  "per_question": [
    {"question": "2 + 3", "expected": "5", "is_correct": true}
  ],
  "detected_equations": [
    {"equation": "2 + 3 = 5", "expected": "5", "is_correct": true}
  ]
}
```

## OCR engines (handwriting note)

The OCR agent has two backends and picks automatically:

| Backend | When used | Handwriting quality |
|---------|-----------|---------------------|
| **Mistral** (free tier, Pixtral vision) | when `MISTRAL_API_KEY` is set | ✅ Good |
| **Tesseract** | no key set, or Mistral fails | ❌ Poor on children's writing |

### Enable free Mistral OCR (recommended)

1. Get a **free** API key at <https://console.mistral.ai/api-keys> (free tier,
   no credit card).
2. Copy `.env.example` to `.env` and paste the key:
   ```
   MISTRAL_API_KEY=your_key_here
   ```
3. Start the app: `docker compose up --build`
   (compose reads `.env` automatically).

Check `GET /` — `"ocr_engine"` will read `"mistral"` when the key is active.

Without a key the app still runs end-to-end on Tesseract, but scores on real
handwriting will be unreliable.

## Project layout

```
app/
  main.py              FastAPI endpoints
  graph.py             LangGraph wiring (2 agent nodes)
  schemas.py           response models
  assignments.py       hardcoded answer keys
  agents/
    ocr_agent.py       Agent 1 — Tesseract OCR
    grading_agent.py   Agent 2 — scoring + feedback
Dockerfile
docker-compose.yml
requirements.txt
```
