# Phase 2 Implementation Plan: RAG-Powered Drill System

## Context

The app has a working OCR + grading pipeline. Drill generation is already wired and saving Drill rows
silently, but no student UI exists to surface them. Additionally, PastPaper semantic retrieval is
missing — drills are currently zero-shot with no reference context. This phase adds:
1. pgvector to PostgreSQL (semantic similarity for drill context retrieval)
2. RAG-augmented drill generation (retrieved past papers enrich the prompt)
3. Complete student drill UI (feedback page preview + /student/drills dashboard + drill detail)

---

## Infrastructure: pgvector Setup

**Step 1 — Start Docker container**

`pgvector/pgvector:pg18` confirmed available on Docker Hub.

**Step 2 — Docker container**
```bash
docker run -d \
  --name postgres-vector \
  -e POSTGRES_PASSWORD=yourpassword \
  -p 5433:5432 \
  pgvector/pgvector:pg18

pg_dump -h localhost -p 5432 -U postgres -d <dbname> > backup.sql
psql -h localhost -p 5433 -U postgres -d postgres -c "CREATE DATABASE <dbname>;"
psql -h localhost -p 5433 -U postgres -d <dbname> < backup.sql
```
Update DATABASE_URL in `.env` to use port 5433.

**Step 3 — Enable extension**
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## Schema Changes

**File: models.py**

Add to PastPaper model:
```python
from pgvector.sqlalchemy import Vector

# Inside PastPaper class:
embedding_vector = db.Column(Vector(1536), nullable=True)
```
The NULL check (embedding_vector IS NULL) serves as the "not yet embedded" flag.
No separate boolean flag needed.

**Migration:**
```bash
flask db migrate -m "Add embedding vector to past_papers"
flask db upgrade
```
Then create the ivfflat index manually (not in migration, run in psql after initial batch embedding):
```sql
CREATE INDEX ON past_papers USING ivfflat (embedding_vector vector_cosine_ops)
WITH (lists = 100);
```

---

## New File: embedding_service.py

```python
from openai import OpenAI
from models import PastPaper
from extensions import db  # or however db is imported in this project
import json

client = OpenAI()  # reads OPENAI_API_KEY from env automatically

def _build_embed_text(paper):
    tags = ", ".join(paper.topic_tags) if paper.topic_tags else ""
    return f"{paper.translated_english_text} [MODE: {paper.task_mode}] [TAGS: {tags}]"

def embed_paper(paper):
    text = _build_embed_text(paper)
    response = client.embeddings.create(input=text, model="text-embedding-3-small")
    paper.embedding_vector = response.data[0].embedding
    db.session.commit()

def embed_all_unembedded():
    """Embed all papers with NULL embedding_vector. Returns count processed."""
    papers = PastPaper.query.filter(PastPaper.embedding_vector == None).all()
    for paper in papers:
        embed_paper(paper)
    return len(papers)

def find_similar_papers(query_text, top_k=3):
    """Return top_k PastPaper objects most similar to query_text."""
    response = client.embeddings.create(input=query_text, model="text-embedding-3-small")
    query_vector = response.data[0].embedding
    results = (
        PastPaper.query
        .filter(PastPaper.embedding_vector != None)
        .order_by(PastPaper.embedding_vector.cosine_distance(query_vector))
        .limit(top_k)
        .all()
    )
    return results
```

---

## Config Changes

**config.py** — Add:
```python
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
```
The OpenAI Python client reads OPENAI_API_KEY from the environment automatically.

**.env** — Add:
```
OPENAI_API_KEY=sk-...
```

**requirements.txt** — Add:
```
openai>=1.0.0
pgvector>=0.3.0
```

---

## Route 1: /instructor/rebuild-embeddings

**app.py**
```python
@app.route('/instructor/rebuild-embeddings', methods=['GET', 'POST'])
@login_required
@instructor_only
def rebuild_embeddings():
    total = PastPaper.query.count()
    unembedded = PastPaper.query.filter(PastPaper.embedding_vector == None).count()
    if request.method == 'POST':
        processed = embed_all_unembedded()
        flash(f'Embedded {processed} papers.', 'success')
        return redirect(url_for('rebuild_embeddings'))
    return render_template('instructor_rebuild_embeddings.html',
                           total=total, unembedded=unembedded)
```

**templates/instructor_rebuild_embeddings.html**

Simple page showing "X of Y papers embedded", a POST form button "Embed Unembedded Papers",
and a note that this calls the OpenAI API (~$0.02/million tokens).

---

## Prompt + LLM Changes

**prompts.py** — Extend DRILL_GENERATOR_PROMPT with a REFERENCE QUESTIONS section:
```
REFERENCE QUESTIONS (use these as stylistic and structural models):
{reference_questions}
```
Where `{reference_questions}` is a formatted block of retrieved papers.

**llm_client.py** — Update generate_drill() signature:
```python
def generate_drill(self, error_category, student_reasoning, retrieved_papers=None):
```
Before building the prompt:
```python
if retrieved_papers:
    ref_text = "\n\n".join([
        f"--- Question {i+1} ---\n{p.translated_english_text}\nCorrect answer: {json.dumps(p.ground_truth_json)}"
        for i, p in enumerate(retrieved_papers)
    ])
else:
    ref_text = "No reference questions available."
```
Inject `ref_text` into the prompt as `{reference_questions}`.

**app.py** — Update the generate_drill() caller (wherever it currently lives):
```python
from embedding_service import find_similar_papers

similar = find_similar_papers(f"{error_category} {student_reasoning_text}", top_k=3)
drill_result = client.generate_drill(error_category, student_reasoning_text, retrieved_papers=similar)
```

---

## Route 2: /student/drills

**app.py**
```python
@app.route('/student/drills')
@login_required
@student_only
def student_drills():
    drills = Drill.query.filter_by(target_user_id=session['user_id']).order_by(Drill.created_at.desc()).all()
    return render_template('student_drills.html', drills=drills)
```

**templates/student_drills.html**

List of drills: error category targeted, date created, link to drill detail page.

---

## Route 3: /student/drill/<drill_id>

**app.py**
```python
@app.route('/student/drill/<drill_id>')
@login_required
@student_only
def student_drill_detail(drill_id):
    drill = Drill.query.get_or_404(drill_id)
    if str(drill.target_user_id) != session['user_id']:
        abort(403)
    return render_template('student_drill_detail.html', drill=drill)
```

**templates/student_drill_detail.html**

- Shows `drill.problem_json` (the question)
- "Reveal Solution" button: JavaScript toggle reveals `drill.solution_json` (hidden by default with CSS)
- No server round-trip needed — solution is already in the page HTML, shown/hidden via JS

---

## Template Modifications

**templates/student_feedback.html**

In the `student_feedback` route, also fetch the most recent drill for the student:
```python
drill = Drill.query.filter_by(target_user_id=session['user_id']).order_by(Drill.created_at.desc()).first()
```
Pass `drill` to the template. In the template, add below the feedback section:
```html
{% if drill %}
<div class="drill-preview">
  <h3>New Drill Available</h3>
  <p>{{ drill.problem_json.get('question', '')[:200] }}...</p>
  <a href="{{ url_for('student_drill_detail', drill_id=drill.id) }}">Start Drill</a>
</div>
{% endif %}
```

**templates/student_dashboard.html**

Add "My Drills" section: count of drills for current user + link to /student/drills.

---

## Implementation Order

1. Infrastructure: verify pgvector pg18 Docker image; enable extension in PostgreSQL
2. Dependencies: add `openai`, `pgvector` to requirements.txt; install in venv
3. Config: add OPENAI_API_KEY to .env and config.py
4. Schema: add `embedding_vector` column to PastPaper; generate + apply migration
5. embedding_service.py: create with embed_paper, embed_all_unembedded, find_similar_papers
6. prompts.py: extend DRILL_GENERATOR_PROMPT with reference questions section
7. llm_client.py: update generate_drill() to accept + inject retrieved_papers
8. app.py: add /instructor/rebuild-embeddings route
9. app.py: add /student/drills and /student/drill/<id> routes
10. app.py: update generate_drill caller to pass retrieved_papers
11. Templates: create instructor_rebuild_embeddings.html, student_drills.html, student_drill_detail.html
12. Template mods: student_feedback.html (drill preview), student_dashboard.html (drill count)
13. Initial embedding: instructor triggers /instructor/rebuild-embeddings to embed all existing papers
14. Create ivfflat index (after embedding): run CREATE INDEX in psql

---

## Verification

1. `flask run` — no import errors after adding deps
2. Login as instructor -> /instructor/rebuild-embeddings -> click "Embed Unembedded Papers"
   - Verify: `SELECT count(*) FROM past_papers WHERE embedding_vector IS NOT NULL;`
3. Login as student -> open a past paper -> submit reasoning -> feedback page shows drill preview
4. Navigate to /student/drills -> drill list appears
5. Click a drill -> problem shows, "Reveal Solution" button toggles solution via JS
6. Verify generate_drill in app.py passes retrieved_papers with 3 results

---

## Critical Files

| File | Change |
|------|--------|
| models.py | Add `embedding_vector = Vector(1536)` to PastPaper |
| app.py | 3 new routes + update drill caller + pass drill to student_feedback |
| llm_client.py | Update generate_drill() to accept retrieved_papers |
| prompts.py | Add reference questions section to DRILL_GENERATOR_PROMPT |
| config.py | Add OPENAI_API_KEY |
| requirements.txt | Add openai, pgvector |
| embedding_service.py | New file — all vector operations |
| templates/ | 3 new files + 2 modified |
