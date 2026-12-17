# ICT AI Meeting Assistant
## Enterprise AI Meeting Summaries & Action-Item Platform

A full-stack, enterprise-grade AI web application designed for **Infiniti Code Tech (ICT)** to automate meeting documentation, conversation analysis, decision logging, action-item tracking with transcript timestamp grounding, multi-role review & approval workflows, version history, and formal executive exports (PDF & DOCX).

---

## 🌟 Key Capabilities & Architectural Pillars

1. **Multi-Format Transcript Parsing & Ingestion**:
   - Native parsing of `.txt`, `.docx`, `.vtt` (WebVTT), and `.srt` (SubRip) subtitle and transcript formats.
   - Preserves exact speaker names, timestamps (`00:04:35`), and chronological conversational segments in PostgreSQL.
   - Enforces strict file type and 15MB file size validation.

2. **Grounded AI Analysis with Prompt-Injection Resistance**:
   - Converts meeting transcripts into strictly typed JSON structures (Overview, Key Discussion Points, Decisions, Action Items, Unresolved Questions, Risks).
   - **Zero Hallucination Rules**:
     - Never invents an employee name (returns `null` if unassigned).
     - Never invents a deadline (returns `null` if unstated).
     - Never invents decisions or fake transcript quotes.
     - Mandates supporting transcript quote evidence and segment timestamps for every action item.
   - **Prompt Injection Defense**: Transcript contents are isolated in untrusted delimiters `<UNTRUSTED_MEETING_TRANSCRIPT>` and cannot override system instructions.
   - Multi-provider support: Google Gemini (`gemini-1.5-flash`), OpenAI (`gpt-4o-mini`), and an intelligent local deterministic NLP analyzer ensuring 100% offline functionality.

3. **Role-Based Access Control (RBAC)**:
   - **Workspace Administrator**: Manages workspace configuration, user accounts, role assignments, and views audit logs.
   - **Meeting Organizer**: Creates meetings, manages participants and agendas, uploads transcripts, and triggers AI summaries.
   - **Reviewer / Editor**: Reviews AI drafts, modifies tasks and owners, approves or rejects action items, verifies evidence against raw transcripts, and signs off on final reports.
   - **Meeting Participant**: Accesses authorized meetings, views approved summaries, monitors assigned tasks, and updates personal task completion status.

4. **Human Review, Approval & Version History**:
   - Strict versioning (`v1`, `v2`, `v3`...): regenerating an AI summary never overwrites previous summaries.
   - State machine: `Draft` &rarr; `Under Review` &rarr; `Approved` (or `Rejected`).
   - Action items clearly indicate whether they are AI-extracted (`is_ai_generated=True`) or human-edited (`is_human_edited=True`).
   - Unapproved summaries are shielded from general participants.

5. **Executive Export & Reporting**:
   - **Corporate PDF Export**: Built with ReportLab featuring running headers, confidential footers, dynamic page counts (`Page X of Y`), metadata cards, decision tables, action item registers, and styled typography.
   - **Microsoft Word (.docx) Export**: Built with `python-docx` for native editable executive distribution.
   - **Markdown / Plaintext Copy**: One-click clipboard copy.

6. **Global Search**:
   - Instant search across meeting titles, agendas, transcript segments, summaries, and action item tasks with permission filtering.

---

## 🏗️ Technology Stack

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, Lucide React icons.
- **Backend**: FastAPI (Python 3.12), SQLAlchemy 2.0 (Async), Pydantic v2.
- **Database**: PostgreSQL (Production) with automatic SQLite fallback (`sqlite+aiosqlite`) for instant zero-dependency local runs.
- **AI Engines**: Google Gemini API, OpenAI API, and built-in Intelligent NLP Parser.
- **Export Engines**: ReportLab 4.2 (PDF), Python-docx 1.1 (Word).

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.12)
- Node.js 18+ and npm

### 2. Backend Setup
```bash
# 1. Create and activate virtual environment
python -m venv backend_venv
# Windows:
.\backend_venv\Scripts\Activate.ps1
# Linux/macOS:
source backend_venv/bin/activate

# 2. Install dependencies
pip install -r backend/requirements.txt

# 3. Configure environment
cp .env.example .env

# 4. Seed database with realistic demo data
python -m backend.seeds

# 5. Start FastAPI server
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be live at: `http://localhost:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Web application will be live at: `http://localhost:3000`

---

## Workspace Access

Workspace access is invitation-only. Administrators provision employee accounts and assign one of the four workspace roles; open self-registration is disabled to protect workspace data. Local seed data includes sample accounts for development only; replace development credentials and seed data before deploying to production.

---

## 📂 Sample Transcripts Included

Located in `sample_transcripts/`:
- `engineering_standup.txt`: Core engineering sync with action assignments and risks.
- `design_system_review.vtt`: WebVTT subtitle transcript with timestamps and voice tags (`<v Rahul Sharma>`).
- `executive_steering.srt`: SubRip SRT format transcript with numbered sequence cues.
- `product_strategy.docx`: Microsoft Word formatted meeting transcript.

---

## 🧪 Automated Test Suite

Run pytest to verify the full backend test suite:
```bash
$env:PYTHONPATH="."
.\backend_venv\Scripts\pytest .\backend\tests\test_api.py -v
```

All 9 test suites validate:
- System health checks
- JWT authentication & credential verification
- Parsing across all 4 formats (TXT, VTT, SRT, DOCX)
- Role-based meeting security & summary generation
- PDF and DOCX export generation
