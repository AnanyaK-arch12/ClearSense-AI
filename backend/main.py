
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine.ambiguity_detector import (
    detect_lexical_ambiguity,
    detect_syntactic_ambiguity
)


app = FastAPI(
    title="ClearSense AI",
    description="Intelligent Natural Language Ambiguity Identification and Resolution System",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class AnalyzeRequest(BaseModel):
    sentence: str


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

    lexical_result = detect_lexical_ambiguity(sentence)
    syntactic_result = detect_syntactic_ambiguity(sentence)

    detected_ambiguities = []

    if lexical_result["is_ambiguous"]:
        detected_ambiguities.append(lexical_result)

    if syntactic_result["is_ambiguous"]:
        detected_ambiguities.append(syntactic_result)

    return {
        "sentence": sentence,
        "is_ambiguous": len(detected_ambiguities) > 0,
        "detected_ambiguities": detected_ambiguities
    }
