# HireFlow AI — Multi-Agent Placement & Resume Analyzer

HireFlow AI is a full-stack Django 5+ & DRF web application powered by **Google ADK (`google-adk`)** and **Gemini (`gemini-2.5-flash`)** to evaluate resumes against job descriptions, compute ATS skill overlap, provide actionable resume tips, and generate an interactive 5-day interview preparation roadmap.

## Architecture

- **Backend**: Django 5+, Django REST Framework, `django-cors-headers`
- **Database**: MySQL (via `PyMySQL`) with `USE_SQLITE=True` fallback in `.env` for instant local startup
- **Multi-Agent Pipeline (`analyzer/agents/`)**:
  - `tools.py`: `extract_tech_keywords` & `calculate_ats_overlap`
  - `pipeline.py`:
    - `gap_analyzer_agent` (`LlmAgent` with tools & `GapAnalysisOutput` schema, `output_key="gap_analysis_result"`)
    - `interview_prep_agent` (`LlmAgent` reading `{gap_analysis_result}` with `PrepRoadmapOutput` schema, `output_key="prep_roadmap_result"`)
    - `hireflow_orchestrator` (`SequentialAgent` chaining both agents)
  - `services.py`: Runs `InMemoryRunner` + `InMemorySessionService`, parses structured JSON safely, and validates `GEMINI_API_KEY`
- **Frontend (`templates/index.html`)**: Tailwind CSS CDN + vanilla JS dashboard with Autofill Sample, ATS score bar, skill badges, resume tips, interactive 5-day checklist, and history switcher.

## Quickstart

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment (`.env`)**:
   - `USE_SQLITE=True` is enabled by default so no MySQL server is required to start.
   - Set your real `GEMINI_API_KEY` in `.env` before running live analyses.

3. **Run migrations & start server**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py runserver
   ```

4. Open `http://127.0.0.1:8000/` in your browser.

## API Endpoints

- `GET /` — Dashboard UI
- `POST /api/analyze/` — Upsert `CandidateProfile`, run ADK pipeline, save `JobApplication` & 5 `PrepMilestone` rows
- `GET /api/applications/` — List analyzed applications
- `GET /api/applications/<id>/` — Retrieve application details and 5-day milestones
- `PATCH /api/milestones/<id>/toggle/` — Toggle milestone completion status
