from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
POLICY_DIR = Path(os.getenv("POLICY_DIR", ROOT / "data" / "policies"))
POLICY_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="HR Policy & Leave Assistant",
    description=(
        "Portfolio demo for policy retrieval, optional grounded LLM answers, "
        "and a demo leave-request workflow. Uses fictional sample data."
    ),
    version="1.0.0",
)

# Fictional, in-memory demo data only. It is reset whenever the server restarts.
DEMO_BALANCES: dict[str, dict[str, int]] = {
    "demo_employee": {"casual": 8, "sick": 6, "annual": 12}
}
DEMO_REQUESTS: list[dict[str, Any]] = []


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    employee_id: str = Field(default="demo_employee", min_length=1, max_length=80)


class LeaveRequestCreate(BaseModel):
    employee_id: str = Field(default="demo_employee", min_length=1, max_length=80)
    leave_type: str = Field(pattern="^(casual|sick|annual)$")
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=500)


def tokenize(text: str) -> list[str]:
    """Basic tokenization for transparent lexical retrieval."""
    return re.findall(r"[a-z0-9]+", text.lower())


def read_policy_documents() -> list[dict[str, str]]:
    documents = []
    for path in sorted(POLICY_DIR.glob("*.txt")):
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if text:
            documents.append({"source": path.name, "text": text})
    return documents


def chunk_text(text: str, source: str, chunk_words: int = 120) -> list[dict[str, str]]:
    words = text.split()
    chunks = []
    for start in range(0, len(words), chunk_words):
        excerpt = " ".join(words[start : start + chunk_words]).strip()
        if excerpt:
            chunks.append({"source": source, "text": excerpt})
    return chunks


def retrieve(question: str, limit: int = 3) -> list[dict[str, Any]]:
    """Rank policy chunks using term overlap; no external service required."""
    query_terms = set(tokenize(question))
    if not query_terms:
        return []

    scored: list[dict[str, Any]] = []
    for document in read_policy_documents():
        for chunk in chunk_text(document["text"], document["source"]):
            terms = set(tokenize(chunk["text"]))
            if not terms:
                continue
            overlap = len(query_terms.intersection(terms))
            score = overlap / len(query_terms)
            if score > 0:
                scored.append({
                    **chunk,
                    "score": round(score, 3),
                    "matched_terms": sorted(query_terms.intersection(terms)),
                })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:limit]


def generate_grounded_answer(question: str, results: list[dict[str, Any]]) -> str | None:
    """
    Optional LLM answer. Returns None when no API key is configured or provider
    call fails, allowing the app to fall back to retrieved excerpts.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or not results:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        context = "\n\n".join(
            f"[Source: {item['source']}]\n{item['text']}" for item in results
        )
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            instructions=(
                "You are a cautious HR policy assistant. Answer only from the "
                "provided fictional policy excerpts. If the answer is missing, "
                "say it is not covered and advise contacting HR. Never approve "
                "leave, invent policy, or claim access to a real HR system. "
                "Mention the source filename in your answer."
            ),
            input=f"Policy excerpts:\n{context}\n\nQuestion: {question}",
        )
        return response.output_text.strip()
    except Exception:
        return None


@app.get("/")
def home():
    return {
        "project": "HR Policy & Leave Assistant",
        "status": "running",
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "policy_documents": len(read_policy_documents()),
        "llm_enabled": bool(os.getenv("OPENAI_API_KEY")),
    }


@app.post("/ask")
def ask_policy(request: QuestionRequest):
    results = retrieve(request.question)
    if not results:
        return {
            "answer": (
                "I couldn't find a relevant answer in the sample policy files. "
                "Please contact HR to confirm."
            ),
            "mode": "no_match",
            "sources": [],
        }

    answer = generate_grounded_answer(request.question, results)
    if answer:
        mode = "retrieval_augmented_generation"
    else:
        mode = "retrieval_only"
        answer = (
            "I found relevant policy excerpts. Configure OPENAI_API_KEY for "
            "a generated answer; meanwhile, review the source excerpts below."
        )

    return {
        "answer": answer,
        "mode": mode,
        "sources": [
            {
                "file": item["source"],
                "excerpt": item["text"],
                "score": item["score"],
            }
            for item in results
        ],
    }


@app.get("/leave-balance/{employee_id}")
def get_leave_balance(employee_id: str):
    balance = DEMO_BALANCES.get(employee_id)
    if balance is None:
        raise HTTPException(status_code=404, detail="Demo employee not found")
    return {"employee_id": employee_id, "balances": balance, "demo_data": True}


@app.post("/leave-requests", status_code=201)
def create_leave_request(request: LeaveRequestCreate):
    if request.start_date > request.end_date:
        raise HTTPException(status_code=400, detail="Start date must be on or before end date")

    balance = DEMO_BALANCES.get(request.employee_id)
    if balance is None:
        raise HTTPException(status_code=404, detail="Demo employee not found")

    days_requested = (request.end_date - request.start_date).days + 1
    available = balance.get(request.leave_type, 0)
    if days_requested > available:
        raise HTTPException(
            status_code=400,
            detail=f"Requested {days_requested} calendar days; demo balance is {available}",
        )

    record = {
        "request_id": f"DEMO-{len(DEMO_REQUESTS) + 1:04d}",
        **request.model_dump(mode="json"),
        "days_requested": days_requested,
        "status": "pending_review",
        "demo_data": True,
        "note": "This is a demo only; no real HR system was contacted.",
    }
    DEMO_REQUESTS.append(record)
    return record


@app.get("/leave-requests")
def list_leave_requests():
    return {"requests": DEMO_REQUESTS, "demo_data": True}


@app.post("/policies/upload", status_code=201)
async def upload_policy(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only UTF-8 .txt policy files are supported")

    filename = Path(file.filename).name
    content = await file.read()
    if len(content) > 1_000_000:
        raise HTTPException(status_code=413, detail="File must be 1 MB or smaller")

    try:
        decoded = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be valid UTF-8 text")

    if not decoded.strip():
        raise HTTPException(status_code=400, detail="Policy file cannot be empty")

    destination = POLICY_DIR / filename
    destination.write_text(decoded, encoding="utf-8")
    return {"uploaded_file": filename, "characters": len(decoded)}


@app.get("/policies")
def list_policies():
    return {"files": [item["source"] for item in read_policy_documents()]}
