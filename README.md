# HR Policy & Leave Workflow Assistant

A portfolio project demonstrating policy-document retrieval, optional grounded LLM responses, REST APIs, JSON validation, and a demo leave-request workflow.

**Important:** This is a learning demo. It uses fictional sample policy text and in-memory demo employee data. It does not connect to Darwinbox or any real HR system. Do not use real employee data.

## Features

- Ask questions about sample HR policy documents
- Retrieve relevant policy excerpts and source filenames
- Optional LLM answer generation grounded in retrieved excerpts
- FastAPI REST endpoints with interactive Swagger UI
- Pydantic request validation and clear HTTP errors
- Demo leave-balance lookup and leave request submission
- Upload additional UTF-8 `.txt` policy files
- Unit tests for core endpoints

## Technology

Python, FastAPI, REST APIs, JSON, Pydantic, lexical retrieval, optional OpenAI API, pytest, Git/GitHub.

## Setup

Use Python 3.10+.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to test endpoints.

The application works without an API key in retrieval-only mode.

## Optional LLM mode

Set environment variables before starting the server. Keep your API key private and never commit it.

PowerShell:
```powershell
$env:OPENAI_API_KEY="your-api-key"
$env:OPENAI_MODEL="gpt-4.1-mini"
uvicorn app.main:app --reload
```

macOS/Linux:
```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="gpt-4.1-mini"
uvicorn app.main:app --reload
```

LLM API use may incur charges. If the provider is unavailable, the application falls back to retrieved excerpts.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health and configuration |
| POST | `/ask` | Retrieve policy excerpts and optionally generate an answer |
| GET | `/policies` | List policy files |
| POST | `/policies/upload` | Upload a UTF-8 `.txt` policy |
| GET | `/leave-balance/{employee_id}` | Retrieve demo leave balance |
| POST | `/leave-requests` | Validate and create demo leave request |
| GET | `/leave-requests` | List demo requests |

### Ask a question

POST `/ask`

```json
{
  "question": "How many casual leave days are available?",
  "employee_id": "demo_employee"
}
```

### Submit a demo leave request

POST `/leave-requests`

```json
{
  "employee_id": "demo_employee",
  "leave_type": "casual",
  "start_date": "2026-12-10",
  "end_date": "2026-12-11",
  "reason": "Personal work"
}
```

### Check demo leave balance

```bash
curl http://127.0.0.1:8000/leave-balance/demo_employee
```

## Retrieval approach and limitations

The starter uses transparent term-overlap retrieval over text chunks. If an API key is configured, retrieved excerpts are sent to the LLM with instructions to answer only from the supplied context and mention source filenames. This is a small portfolio baseline, not production semantic search. A future improvement is embedding-based vector retrieval, persistent storage, authentication, and integration tests.

## Run tests

```bash
pytest
```

## Upload to GitHub

Create an empty GitHub repository, then run these commands from the project directory:

```bash
git init
git add .
git commit -m "Build HR policy and leave workflow assistant"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/hr-policy-leave-assistant.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

## Resume description (use after you run and verify the project)

**HR Policy & Leave Workflow Assistant | Python, FastAPI, REST APIs, JSON**
- Implemented a policy retrieval API that returns relevant HR policy excerpts and source filenames, with optional LLM-generated answers grounded in retrieved context.
- Developed validated REST endpoints for demo leave balance and leave request workflows using Pydantic schemas and structured JSON.

Only claim the optional LLM/RAG functionality after configuring and testing it.
