# ClearSense AI

### Understand Before You Respond.

**An Intelligent Natural Language Ambiguity Identification and Resolution System**

ClearSense AI is an NLP-based system that identifies supported forms of ambiguity in natural language, evaluates contextual evidence, and interacts with humans when the intended meaning cannot be determined confidently.

Instead of silently choosing an interpretation, ClearSense AI follows an **understand-before-resolving** approach.

---

## 1. Problem Statement

Natural language frequently contains ambiguity. A single word, sentence structure, or pronoun can have multiple interpretations.

For example:

- **Lexical ambiguity:** "I went to the bank." — Does *bank* refer to a financial institution or the land beside a river?
- **Syntactic ambiguity:** "I saw the man with the telescope." — Did the speaker use a telescope, or did the man have one?
- **Referential ambiguity:** "Ravi told Arjun that he was selected." — Does *he* refer to Ravi or Arjun?

Systems that immediately assume an interpretation risk producing incorrect or misleading responses.

ClearSense AI addresses this problem through ambiguity identification, contextual evidence analysis, and human-agent clarification.

---

## 2. Proposed Solution

ClearSense AI implements a modular NLP pipeline that:

1. Analyzes incoming natural language.
2. Detects supported lexical, syntactic, and referential ambiguity.
3. Generates possible interpretations or reference candidates.
4. Evaluates additional context for relevant evidence.
5. Requests clarification when the available evidence is insufficient.
6. Interprets human responses using an explainable rule-based mechanism.
7. Produces a validated resolution.

The system distinguishes between cases where contextual evidence is sufficient and cases where human input is required.

---

## 3. Core Features

### 3.1 Lexical Ambiguity Detection

Identifies supported words with multiple meanings.

Currently supported ambiguous words:

- Bank
- Bat
- Crane
- Match
- Light

The detector uses:
- spaCy lemmatization.
- Part-of-speech filtering.
- Nearby contextual keywords.
- Rule-based interpretation scoring.

When contextual scores are equal, the system marks the interpretation as unresolved rather than arbitrarily selecting one.

### 3.2 Syntactic Ambiguity Detection

Identifies supported sentence structures that can produce multiple interpretations.

Currently implemented patterns include:

- Adjective and infinitive constructions, such as "The chicken is ready to eat."
- Prepositional attachment constructions, such as "I saw the man with the telescope."

spaCy dependency parsing helps identify the relevant grammatical relationships.

### 3.3 Referential Ambiguity Detection

Identifies pronouns that may refer to multiple preceding noun phrases.

For example:

"Ravi told Arjun that he was selected."

Possible references:
- Ravi
- Arjun

The detector uses:
- Noun phrase extraction.
- Pronoun identification.
- Token positions.
- Dependency information.
- Number morphology and coordinated noun groups for supported plural-reference cases.

### 3.4 Context-Aware Resolution

The context analyzer evaluates additional sentences to determine whether they provide evidence supporting a particular reference.

Example:

**Original sentence:**

"Ravi told Arjun that he was selected."

**Additional context:**

"Arjun received the selection email."

The system identifies supporting evidence for Arjun and resolves the reference.

If evidence supports multiple candidates, the system keeps the ambiguity unresolved and requests clarification.

### 3.5 IntentLock — Human-Agent Clarification

IntentLock is ClearSense AI's clarification mechanism.

Rather than silently guessing, it generates a targeted question when multiple interpretations remain possible.

Example:

**Agent:** Who does "he" refer to?

**Human:** Arjun was the person selected.

**Agent:** The intended reference is Arjun.

IntentLock supports:
- Targeted clarification questions.
- Candidate-based response matching.
- Explicit name identification.
- Ordinal responses such as "the first person" and "option two."
- Detection of responses mentioning multiple candidates.
- Follow-up clarification.
- A maximum of three clarification turns.

The current implementation uses explainable rule-based response interpretation rather than claiming unrestricted natural-language understanding.

### 3.6 Validated Resolution

The resolution engine checks whether a selected reference matches one of the available candidates.

It returns:
- Resolution status.
- Ambiguous reference.
- Resolved reference.
- Human clarification resolution method.
- An explanation of the resulting interpretation.

Invalid selections are rejected.

---

## 4. System Architecture

```text
                 USER INPUT
                      |
                      v
             REACT + TYPESCRIPT
                 FRONTEND
                      |
                      v
                FASTAPI BACKEND
                      |
                      v
             NLP PROCESSING PIPELINE
                      |
             SPACY NLP MODEL
                      |
                      v
             AMBIGUITY DETECTION
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       LEXICAL    SYNTACTIC   REFERENTIAL
      DETECTION   DETECTION   DETECTION
          |           |           |
          |           |           v
          |           |     CONTEXT ANALYSIS
          |           |           |
          |           |      +----+----+
          |           |      |         |
          |           |      v         v
          |           |   RESOLVED  UNRESOLVED
          |           |      |         |
          |           |      |         v
          |           |      |     INTENTLOCK
          |           |      |         |
          |           |      |         v
          |           |      |    HUMAN RESPONSE
          |           |      |         |
          |           |      |         v
          |           |      |   RESPONSE MATCHING
          |           |      |         |
          +-----------+------+---------+
                                 |
                                 v
                        RESOLUTION ENGINE
                                 |
                                 v
                         FINAL RESULT
                                 |
                                 v
                          FRONTEND UI
```

### Technology Responsibilities

| Component | Responsibility |
|---|---|
| React | User interface |
| TypeScript | Frontend type safety |
| Vite | Frontend development and build |
| FastAPI | Backend API |
| Python | NLP and decision-making logic |
| spaCy | Linguistic analysis and dependency parsing |
| Pydantic | Request validation |
| pytest | Backend testing |

---

## 5. Project Structure

```text
ClearSense-AI/
|
|-- backend/
|   |
|   |-- engine/
|   |   |-- ambiguity_detector.py
|   |   |-- context_analyzer.py
|   |   |-- intent_lock.py
|   |   |-- nlp_pipeline.py
|   |   |-- resolution_engine.py
|   |   |-- __init__.py
|   |
|   |-- evaluation/
|   |   |-- dataset.json
|   |   |-- dataset_expanded.json
|   |   |-- evaluate.py
|   |
|   |-- tests/
|   |   |-- conftest.py
|   |   |-- test_agent_interaction.py
|   |   |-- test_ambiguity_detector.py
|   |   |-- test_api.py
|   |   |-- test_evaluation.py
|   |
|   |-- main.py
|   |-- requirements.txt
|   |-- requirements-dev.txt
|
|-- frontend/
|   |
|   |-- src/
|   |   |-- App.tsx
|   |   |-- App.css
|   |   |-- index.css
|   |   |-- main.tsx
|   |
|   |-- package.json
|   |-- package-lock.json
|
|-- .gitignore
|-- README.md
```

---

## 6. Human-Agent Interaction Workflow

The Human-Agent Interaction mechanism is designed to prevent unsupported assumptions during referential ambiguity resolution.

Consider:

"Ravi told Arjun that he was selected."

**Step 1 — Detection**

The system identifies the pronoun "he" and extracts Ravi and Arjun as possible references.

**Step 2 — Context evaluation**

If additional context uniquely supports one candidate, the system can resolve the reference through contextual evidence.

**Step 3 — Clarification**

If contextual evidence is missing, conflicting, or insufficient, IntentLock generates a clarification question.

**Step 4 — Human response interpretation**

The system checks whether the response identifies exactly one available candidate.

**Step 5 — Follow-up**

If the response remains unclear, the agent requests clarification again, subject to the three-turn limit.

**Step 6 — Resolution**

Once the human identifies a valid candidate, the resolution engine validates the selection and returns the resolved interpretation.

If the clarification limit is reached, the frontend can request an explicit candidate selection.

---

## 7. API Documentation

The backend exposes the following endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Backend welcome and status |
| GET | `/health` | Health check |
| POST | `/analyze` | Detect ambiguity and analyze context |
| POST | `/resolve` | Resolve a reference using an explicit selection |
| POST | `/interact` | Process a human-agent clarification turn |

### POST `/analyze`

Example request:

```json
{
  "sentence": "Ravi told Arjun that he was selected.",
  "context": [
    "Arjun received the selection email."
  ]
}
```

The response includes:
- Detected ambiguities.
- Context analysis.
- Resolution information, if available.
- Clarification information, if required.

### POST `/resolve`

Example request:

```json
{
  "sentence": "Ravi told Arjun that he was selected.",
  "selected_reference": "Arjun"
}
```

The endpoint validates the selected reference against the detected candidates.

### POST `/interact`

Example request:

```json
{
  "sentence": "Ravi told Arjun that he was selected.",
  "human_response": "Arjun",
  "conversation_history": [],
  "turn_count": 0
}
```

Possible response statuses include:

- `resolved`
- `needs_clarification`
- `max_turns_reached`
- `no_referential_ambiguity`
- `no_clarification_required`

### API Documentation Interface

When the backend is running, FastAPI's interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

---

## 8. Installation and Local Setup

### Prerequisites

- Python
- Node.js and npm
- Git

### Step 1 — Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ClearSense-AI
```

Replace the placeholder with your actual repository URL.

### Step 2 — Set up the backend

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Install development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

The backend requirements install spaCy and its English language model.

### Step 3 — Start the backend

From the `backend` directory:

```powershell
python -m uvicorn main:app --reload
```

Backend address:

```text
http://127.0.0.1:8000
```

### Step 4 — Set up the frontend

Open another terminal:

```powershell
cd frontend

npm ci
```

Create a `.env` file inside the frontend directory:

```env
VITE_API_URL=http://127.0.0.1:8000
```

### Step 5 — Start the frontend

```powershell
npm.cmd run dev
```

Frontend address:

```text
http://localhost:5173
```

The frontend communicates with the FastAPI backend through the configured API URL.

---

## 9. Testing and Evaluation

ClearSense AI includes automated backend tests and a separate evaluation pipeline.

### Backend Tests

Run:

```powershell
python -m pytest .\backend\tests -v
```

The test suite covers:
- Lexical ambiguity detection.
- Syntactic ambiguity detection.
- Referential ambiguity detection.
- Context-based resolution.
- API request and response behavior.
- Human-agent interaction.
- Clarification turn handling.
- Resolution validation.

### Evaluation Pipeline

Run the default expanded evaluation dataset:

```powershell
python .\backend\evaluation\evaluate.py
```

Run the original dataset:

```powershell
python .\backend\evaluation\evaluate.py --dataset .\backend\evaluation\dataset.json
```

The evaluation pipeline reports:
- Accuracy.
- Precision.
- Recall.
- F1-score.
- Category-level performance.
- Context-resolution accuracy.

**Evaluation note:** The current expanded dataset contains 34 curated examples. Its reported results measure performance on those examples only. They should not be interpreted as proof of equivalent performance on arbitrary real-world language.

### Frontend Production Build

```powershell
cd frontend

npm.cmd run build
```

### Frontend Linting

```powershell
npm.cmd run lint
```

---

## 10. Engineering Decisions

### Reusable NLP Model

The spaCy model is loaded through an `lru_cache`-decorated function. This avoids repeatedly loading the model for every processing operation.

### Modular Architecture

Detection, context analysis, clarification, linguistic processing, and resolution are separated into individual modules.

This makes the system easier to test, maintain, and extend.

### Evidence Before Resolution

Context analysis records the evidence supporting each candidate. If multiple candidates receive supporting evidence, the system avoids making an unsupported decision.

### Explicit Human Confirmation

The resolution engine validates the selected reference against the available candidates instead of accepting arbitrary input.

### Bounded Clarification

Human-agent interaction uses a maximum of three clarification turns to prevent indefinite clarification loops.

---

## 11. Current Limitations

ClearSense AI is a focused NLP prototype with explicitly supported linguistic patterns.

Current limitations include:

- Lexical detection supports a predefined vocabulary rather than every ambiguous word in English.
- Syntactic detection covers selected grammatical patterns, not every possible syntactic ambiguity.
- Referential detection relies on extracted preceding noun phrases and supported compatibility rules.
- Context analysis uses predefined textual evidence patterns rather than unrestricted semantic reasoning.
- The human-response interpreter uses rule-based candidate matching, not a general-purpose conversational language model.
- The context confidence value is a heuristic score, not a statistically calibrated probability.
- Evaluation results are based on a small curated dataset and do not establish general language-understanding performance.
- The current implementation does not use a persistent database or external LLM service.

These limitations define the current implementation's scope and provide opportunities for further development.

---

## 12. Future Scope

Potential improvements include:

- Broader lexical ambiguity coverage.
- More syntactic ambiguity patterns.
- Advanced coreference resolution.
- Semantic similarity-based context analysis.
- Improved natural-language human-response interpretation.
- Larger and more diverse evaluation datasets.
- Calibrated confidence estimation.
- Multilingual ambiguity detection.
- Integration with downstream AI agents and language models.
- Persistent conversational context and history.

---

## 13. Project Objective

ClearSense AI explores a central challenge in natural language intelligence:

**An intelligent system should identify uncertainty before committing to an interpretation.**

By combining linguistic analysis, contextual evidence, explainable decision-making, and human-agent interaction, the project demonstrates a structured approach to ambiguity identification and resolution.

---

### ClearSense AI

**Understand Before You Respond.**