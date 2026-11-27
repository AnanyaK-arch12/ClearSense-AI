
import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator


# Support imports when running from either the project root
# or the backend directory.
if __package__:
    from .engine.ambiguity_detector import (
        detect_lexical_ambiguity,
        detect_syntactic_ambiguity,
        detect_referential_ambiguity,
    )

    from .engine.context_analyzer import analyze_referential_context

    from .engine.intent_lock import (
        generate_clarification,
        interpret_human_response,
    )

    from .engine.resolution_engine import resolve_referential_ambiguity

else:
    from engine.ambiguity_detector import (
        detect_lexical_ambiguity,
        detect_syntactic_ambiguity,
        detect_referential_ambiguity,
    )

    from engine.context_analyzer import analyze_referential_context

    from engine.intent_lock import (
        generate_clarification,
        interpret_human_response,
    )

    from engine.resolution_engine import resolve_referential_ambiguity


app = FastAPI(
    title="ClearSense AI",
    description=(
        "Intelligent Natural Language Ambiguity "
        "Identification and Resolution System"
    ),
    version="1.1.0",
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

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


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class AnalyzeRequest(BaseModel):
    sentence: str = Field(min_length=1, max_length=2000)
    context: list[str] = Field(default_factory=list)

    @field_validator("sentence")
    @classmethod
    def sentence_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "Sentence must not be empty or whitespace-only."
            )
        return value


class ResolveRequest(BaseModel):
    sentence: str = Field(min_length=1, max_length=2000)
    selected_reference: str = Field(min_length=1, max_length=200)

    @field_validator("sentence")
    @classmethod
    def sentence_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "Sentence must not be empty or whitespace-only."
            )
        return value


class InteractionMessage(BaseModel):
    role: Literal["agent", "human"]
    content: str = Field(min_length=1, max_length=1000)


class InteractionRequest(BaseModel):
    sentence: str = Field(min_length=1, max_length=2000)
    human_response: str = Field(min_length=1, max_length=1000)

    conversation_history: list[InteractionMessage] = Field(
        default_factory=list,
        max_length=10,
    )

    turn_count: int = Field(default=0, ge=0, le=3)

    @field_validator("sentence")
    @classmethod
    def sentence_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "Sentence must not be empty or whitespace-only."
            )
        return value


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def prepare_history(messages):
    """Convert messages to response dictionaries and retain the latest 10."""
    return [
        message.model_dump()
        for message in messages
    ][-10:]


# --------------------------------------------------
# BASIC ENDPOINTS
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to ClearSense AI",
        "status": "Backend running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "ClearSense AI",
    }


# --------------------------------------------------
# AMBIGUITY ANALYSIS
# --------------------------------------------------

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
        referential_result,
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
            referential_result["possible_references"],
        )

        if context_result["status"] == "resolved":
            resolution_result = {
                "status": "resolved",
                "resolved_reference": context_result["resolved_reference"],
                "resolution_method": "context",
                "confidence": context_result["confidence"],
                "evidence": context_result["evidence"],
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
        "clarification": clarification_result,
    }


# --------------------------------------------------
# DIRECT REFERENTIAL RESOLUTION
# --------------------------------------------------

@app.post("/resolve")
def resolve_sentence(request: ResolveRequest):

    referential_result = detect_referential_ambiguity(
        request.sentence
    )

    if not referential_result["is_ambiguous"]:
        return {
            "status": "no_referential_ambiguity",
            "message": (
                "No supported referential ambiguity was detected."
            ),
        }

    resolution_result = resolve_referential_ambiguity(
        referential_result,
        request.selected_reference,
    )

    # Identify direct user selection separately from
    # conversational human-agent clarification.
    if resolution_result["status"] == "resolved":
        resolution_result["resolution_method"] = (
            "explicit_user_selection"
        )

    return {
        "sentence": request.sentence,
        "resolution": resolution_result,
    }


# --------------------------------------------------
# HUMAN-AGENT INTERACTION (INTENTLOCK)
# --------------------------------------------------

@app.post("/interact")
def interact_with_human(request: InteractionRequest):

    referential_result = detect_referential_ambiguity(
        request.sentence
    )

    current_history = prepare_history(
        request.conversation_history
    )

    if not referential_result["is_ambiguous"]:
        return {
            "status": "no_referential_ambiguity",
            "message": (
                "No supported referential ambiguity "
                "was detected in the supplied sentence."
            ),
            "turn_count": request.turn_count,
            "resolved_reference": None,
            "interpretation": None,
            "reasoning": None,
            "conversation_history": current_history,
            "next_question": None,
            "options": [],
        }

    candidates = referential_result.get(
        "possible_references",
        [],
    )

    if len(candidates) < 2:
        return {
            "status": "no_clarification_required",
            "message": "There are not enough competing references.",
            "turn_count": request.turn_count,
            "resolved_reference": None,
            "interpretation": None,
            "reasoning": None,
            "conversation_history": current_history,
            "next_question": None,
            "options": candidates,
        }

    # Do not accept another response after all three turns are used.
    if request.turn_count >= 3:
        return {
            "status": "max_turns_reached",
            "turn_count": 3,
            "resolved_reference": None,
            "interpretation": None,
            "reasoning": (
                "The maximum number of clarification turns "
                "has already been reached."
            ),
            "conversation_history": current_history,
            "next_question": (
                "Please select one reference explicitly: "
                + " or ".join(candidates)
            ),
            "options": candidates,
        }

    interpretation = interpret_human_response(
        request.human_response,
        candidates,
    )

    updated_history = current_history + [
        {
            "role": "human",
            "content": request.human_response,
        }
    ]

    next_turn = request.turn_count + 1

    if interpretation["status"] == "matched":

        resolution_result = resolve_referential_ambiguity(
            referential_result,
            interpretation["matched_reference"],
        )

        updated_history.append({
            "role": "agent",
            "content": (
                f"The intended reference is "
                f"{interpretation['matched_reference']}."
            ),
        })

        return {
            "status": "resolved",
            "turn_count": next_turn,
            "resolved_reference": interpretation["matched_reference"],
            "interpretation": resolution_result,
            "reasoning": interpretation["reason"],
            "conversation_history": updated_history[-10:],
            "next_question": None,
            "options": candidates,
        }

    if next_turn >= 3:

        updated_history.append({
            "role": "agent",
            "content": (
                "I could not confidently identify the intended "
                "reference. Please select one of the available "
                "references explicitly."
            ),
        })

        return {
            "status": "max_turns_reached",
            "turn_count": next_turn,
            "resolved_reference": None,
            "interpretation": None,
            "reasoning": interpretation["reason"],
            "conversation_history": updated_history[-10:],
            "next_question": (
                "Please select one reference explicitly: "
                + " or ".join(candidates)
            ),
            "options": candidates,
        }

    question = (
        "I couldn't confidently identify the intended person "
        "from that response. Could you clarify whether you mean "
        + " or ".join(candidates)
        + "?"
    )

    updated_history.append({
        "role": "agent",
        "content": question,
    })

    return {
        "status": "needs_clarification",
        "turn_count": next_turn,
        "resolved_reference": None,
        "interpretation": None,
        "reasoning": interpretation["reason"],
        "conversation_history": updated_history[-10:],
        "next_question": question,
        "options": candidates,
    }
