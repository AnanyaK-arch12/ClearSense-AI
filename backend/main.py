import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from engine.ambiguity_detector import (
    detect_lexical_ambiguity,
    detect_syntactic_ambiguity,
    detect_referential_ambiguity
)

from engine.context_analyzer import analyze_referential_context
from engine.intent_lock import generate_clarification
from engine.resolution_engine import resolve_referential_ambiguity


app = FastAPI(
    title="ClearSense AI",
    description="Intelligent Natural Language Ambiguity Identification and Resolution System",
    version="1.0.0"
)


# Allow local development and the deployed frontend.
frontend_origins = os.getenv("FRONTEND_ORIGINS", "")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

if frontend_origins.strip():
    allowed_origins.extend(
        origin.strip().rstrip("/")
        for origin in frontend_origins.split(",")
        if origin.strip()
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    sentence: str
    context: list[str] = Field(default_factory=list)


class ResolveRequest(BaseModel):
    sentence: str
    selected_reference: str


@app.get("/")
def home():
    return {
        "message": "Welcome to ClearSense AI",
        "status": "Backend running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "ClearSense AI"
    }


@app.post("/analyze")
def analyze_sentence(request: AnalyzeRequest):

    sentence = request.sentence
    context = request.context

    lexical_result = detect_lexical_ambiguity(sentence)
    syntactic_result = detect_syntactic_ambiguity(sentence)
    referential_result = detect_referential_ambiguity(sentence)

    detected_ambiguities = []

    for result in [
        lexical_result,
        syntactic_result,
        referential_result
    ]:
        if result["is_ambiguous"]:
            detected_ambiguities.append(result)

    context_result = None
    clarification_result = None
    resolution_result = None

    if referential_result["is_ambiguous"]:

        context_result = analyze_referential_context(
            sentence,
            context,
            referential_result["possible_references"]
        )

        if context_result["status"] == "resolved":
            resolution_result = {
                "status": "resolved",
                "resolved_reference": context_result["resolved_reference"],
                "resolution_method": "context",
                "confidence": context_result["confidence"],
                "evidence": context_result["evidence"]
            }

        else:
            clarification_result = generate_clarification(
                referential_result
            )

    return {
        "sentence": sentence,
        "context": context,
        "is_ambiguous": len(detected_ambiguities) > 0,
        "detected_ambiguities": detected_ambiguities,
        "context_analysis": context_result,
        "resolution": resolution_result,
        "clarification": clarification_result
    }


@app.post("/resolve")
def resolve_sentence(request: ResolveRequest):

    referential_result = detect_referential_ambiguity(
        request.sentence
    )

    if not referential_result["is_ambiguous"]:
        return {
            "status": "no_referential_ambiguity",
            "message": "No supported referential ambiguity was detected."
        }

    resolution_result = resolve_referential_ambiguity(
        referential_result,
        request.selected_reference
    )

    return {
        "sentence": request.sentence,
        "resolution": resolution_result
    }
