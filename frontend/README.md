# ClearSense AI — Frontend

The React + TypeScript frontend for **ClearSense AI**, an NLP-based ambiguity detection and human-agent clarification system.

The interface allows users to submit natural-language sentences, inspect detected ambiguities, understand contextual evidence, and resolve unclear references through explicit human clarification.

## Features

- **Ambiguity Analysis:** Submit sentences for lexical, syntactic, and referential ambiguity detection.
- **Contextual Analysis:** View evidence used by the backend when resolving ambiguous references.
- **Reference Resolution:** Select an intended reference from the available candidates.
- **IntentLock:** Interact with the clarification agent through natural-language responses.
- **Resolution Transparency:** Display whether a reference was resolved using context, natural-language clarification, or explicit user selection.
- **Input Validation:** Prevent empty submissions and handle API errors.
- **Responsive Interface:** Access the analysis workflow through a clean, structured interface.

## Technology Stack

- React
- TypeScript
- Vite
- CSS
- Fetch API

## Project Structure

```text
frontend/
├── public/
├── src/
│   ├── assets/
│   ├── App.tsx
│   ├── App.css
│   ├── index.css
│   └── main.tsx
├── index.html
├── package.json
├── package-lock.json
├── tsconfig.json
└── vite.config.ts
```

## Prerequisites

- Node.js
- npm
- ClearSense AI backend running locally or accessible through a configured API URL.

## Installation

Navigate to the frontend directory:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm ci
```

## Environment Configuration

Create a `.env` file inside the `frontend` directory:

```env
VITE_API_URL=http://127.0.0.1:8000
```

The frontend reads this environment variable as its backend API base URL.

If the variable is not configured, the application falls back to:

```text
http://127.0.0.1:8000
```

## Run Locally

Start the Vite development server:

```powershell
npm.cmd run dev
```

Open the local URL displayed in the terminal, usually:

```text
http://localhost:5173
```

Ensure the backend is running before using the analysis and clarification features.

## Code Quality and Production Build

Run the frontend lint checks:

```powershell
npm.cmd run lint
```

Create an optimized production build:

```powershell
npm.cmd run build
```

Vite generates the production files in the `dist/` directory.

## Backend Integration

The frontend communicates with the FastAPI backend through these endpoints:

| Endpoint | Purpose |
|---|---|
| `POST /analyze` | Analyze a sentence for ambiguity |
| `POST /resolve` | Validate an explicitly selected reference |
| `POST /interact` | Process human-agent clarification |

The API base URL is configured through `VITE_API_URL`.

## Related Documentation

For the complete project overview, backend setup, NLP architecture, API specifications, testing, and evaluation details, see the [root README](../README.md).

---

**ClearSense AI — Understand Before You Respond.**