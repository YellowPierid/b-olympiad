# Handoff - Phylogeny Blindspot Weaver

## Current Status
The application is now **functional**. The reported issue where the app would error out after login has been resolved. The root cause was a missing database schema and a lack of initial user accounts.

## Fixes Implemented

1.  **Database Schema Repair**:
    *   The `migrations/versions` directory was empty, so `flask db upgrade` was not creating any tables.
    *   Manually generated the migration script using `flask db migrate -m "Initial schema"`.
    *   Applied the migration using `flask db upgrade`, creating the `users`, `past_papers`, `submissions`, and `drills` tables in PostgreSQL.
2.  **Initial Account Setup**:
    *   Executed `python create_admin.py` to create the default testing accounts.
    *   **Instructor**: `instructor` / `instructor123`
    *   **Student**: `student` / `student123`
3.  **Robustness Fix in `app.py`**:
    *   Modified the `index` route (`/`) to include a null check for the `user` object. This prevents an `AttributeError` if a session cookie exists for a user that no longer exists in the database (common during development/database resets).

## Key Architectural Decisions

*   **PostgreSQL Mandatory**: The project uses `db.ARRAY(db.String)` in `models.py`. This is a PostgreSQL-specific feature. **Do not use SQLite**, as it will crash when querying papers or creating tables.
*   **OpenRouter Integration**:
    *   Vision Model: `qwen/qwen-vl-max` is used for OCR as it handles scientific diagrams and Thai translation effectively.
    *   Logic Model: `meta-llama/llama-3.1-70b-instruct` handles the grading and tree parsing.
*   **Progressive Disclosure**: The feedback logic in `student_feedback` is tied to `submission.attempt_number`. Attempt 1 hides the solution/critique, while Attempt 2+ reveals it.

## Quick Start (For next session)

1.  **Environment**: Ensure PostgreSQL is running.
2.  **Activation**:
    ```powershell
    venv\Scripts\activate.bat
    ```
3.  **Run**:
    ```bash
    flask run
    ```

## Session 2 Fixes (2026-03-13)

### Infrastructure

* PostgreSQL container must run on port **5433** (not 5432) to match `.env` `DATABASE_URL`.
* Start command: `docker run -d --name phylogeny-db -e POSTGRES_PASSWORD=admin123 -e POSTGRES_USER=postgres -e POSTGRES_DB=phylogeny_weaver -p 5433:5432 pgvector/pgvector:pg16`
* If container already exists: `docker start phylogeny-db`

### Student Practice Page Fixes

Three bugs fixed in `student_practice.html` and `ocr_pipeline.py`:

1. **Broken image (Windows path bug)**
   * Root cause: `os.path.join` on Windows stores backslashes (`static/uploads\file.jpg`).
     The template's `.replace('static/', '')` left `uploads\file.jpg` — invalid as a URL.
   * Fix 1: `ocr_pipeline.py` line 74 — normalize on write: `.replace('\\', '/')`
   * Fix 2: Template `url_for` call also normalizes for existing DB records

2. **Thai text not shown**
   * `original_thai_text` was stored in DB but never rendered.
   * Added "Question (Thai)" card above the English card in `student_practice.html`.

3. **Image area too small**
   * Image was constrained to 50% width inside a 2-column grid.
   * Image moved above the grid at full `max-w-7xl` page width.
   * Layout is now: full-width image → 2-col grid (Thai+English question | answer form).

### Key files changed

* `ocr_pipeline.py` — line 74
* `templates/student_practice.html` — layout restructure

## Pending/Future Tasks

* **Image Assets**: There are several images in `taxa-problem-image/` and `solution-pic/` that can be used for initial testing in the Instructor Upload flow.
* **Error Categories**: The 12 error categories are defined in `prompts.py`. If these need to be adjusted for specific curricula, that is the primary file to modify.
