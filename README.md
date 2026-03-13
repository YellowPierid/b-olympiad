# Phylogeny Blindspot Weaver

Dual-mode phylogenetic training system for biology olympiad students.

## Overview

A web application that helps biology olympiad students practice phylogenetic problem-solving through:

1. **BioOCR Pipeline** (Instructor Tool): Upload Thai/English exam images, extract phylogenetic data via LLM, validate and build problem database
2. **Student Practice System**: Practice interface with progressive disclosure feedback, AI-generated drills, and cohort analytics

## Features

### For Instructors
- Batch upload exam images (Thai/English)
- LLM-powered OCR extraction of phylogenetic problems
- JSON validation interface
- Problem database management

### For Students
- Browse available phylogeny problems
- Submit natural language reasoning
- Progressive disclosure feedback:
  - Attempt 1: Error category only
  - Attempt 2+: Full solution with detailed critique
- AI-generated population genetics interleaving questions
- Personalized drill generation after 10 submissions
- Cohort-based progress tracking (0-10, 10-20, 20-50, 50+)

## Technology Stack

- Backend: Flask (Python 3.10+)
- Database: PostgreSQL 18 via Docker (`pgvector/pgvector:pg18`) on port 5433
- Vector search: pgvector extension + OpenAI `text-embedding-3-small`
- LLM: OpenRouter API (Qwen-VL for OCR, Llama-3.1-70B for grading/drills)
- Embeddings: OpenAI API (for RAG-powered drill context retrieval)
- Frontend: HTML + Tailwind CSS (no build step)
- Auth: Session-based with role differentiation

## Installation

### Prerequisites
- Python 3.10 or higher
- Docker Desktop (for the pgvector PostgreSQL container)
- OpenRouter API key (get from https://openrouter.ai/)
- OpenAI API key (for semantic embeddings — get from https://platform.openai.com/)

### Setup

1. Start the pgvector database container:
```bash
docker run -d --name phylogeny-db \
  -e POSTGRES_PASSWORD=admin123 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=phylogeny_weaver \
  -p 5433:5432 \
  pgvector/pgvector:pg18
```

2. Enable the vector extension:
```bash
docker exec phylogeny-db psql -U postgres -d phylogeny_weaver -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

3. Create virtual environment and install dependencies:
```bash
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

4. Configure environment — edit `.env`:
```
DATABASE_URL=postgresql://postgres:admin123@localhost:5433/phylogeny_weaver
OPENROUTER_API_KEY=your_openrouter_key_here
OPENAI_API_KEY=your_openai_key_here
SECRET_KEY=change_this_in_production
```

5. Initialize database:
```bash
flask db upgrade
```

6. Create admin accounts:
```bash
python create_admin.py
```

7. Run application:
```bash
flask run
```

8. Open browser to http://localhost:5000

## Default Accounts

After running `create_admin.py`, you can log in with:

- **Instructor**: username `instructor`, password `instructor123`
- **Student**: username `student`, password `student123`

## Usage

### Instructor Workflow

1. Log in as instructor
2. Navigate to Upload page
3. Select exam image files (JPG/PNG)
4. Click "Upload and Process"
5. Review extracted JSON in validation interface
6. Edit if needed, then commit to database
7. Navigate to `/instructor/rebuild-embeddings` and click "Embed Unembedded Papers" to enable RAG drill generation
8. Repeat for new problems as they are added

### Student Workflow

1. Log in as student
2. Browse available problems on dashboard
3. Click "Practice" on a problem
4. Read the question and write your reasoning
5. Submit answer
6. Review feedback:
   - First attempt: error category only
   - Second attempt: full solution with critique
7. Practice related population genetics question
8. After 10 submissions, unlock custom AI-generated drills

## Project Structure

```
b-olympiad-genetic/
├── app.py                    # Flask application and routes
├── config.py                 # Configuration settings
├── models.py                 # Database models (includes embedding_vector)
├── llm_client.py            # OpenRouter API wrapper
├── embedding_service.py     # OpenAI embeddings + pgvector similarity search
├── ocr_pipeline.py          # Image processing logic
├── prompts.py               # LLM prompt templates
├── create_admin.py          # Admin account creation script
├── requirements.txt         # Python dependencies
├── static/
│   └── uploads/             # Uploaded exam images
├── templates/
│   ├── base.html            # Base template
│   ├── login.html           # Login page
│   ├── instructor_upload.html
│   ├── instructor_validate.html
│   ├── instructor_rebuild_embeddings.html
│   ├── student_dashboard.html
│   ├── student_practice.html
│   ├── student_feedback.html
│   ├── student_drills.html
│   └── student_drill_detail.html
└── migrations/              # Database migrations
```

## Database Schema

### Users
- id, username, password_hash, role, cohort_group

### PastPapers
- id, source_year, topic_tags, task_mode, original_image_path
- original_thai_text, translated_english_text, ground_truth_json
- embedding_vector (vector(1536) — NULL until embedded via /instructor/rebuild-embeddings)

### Submissions
- id, user_id, paper_id, attempt_number, user_reasoning_text
- parsed_tree_structure, error_category, critique_text
- popgen_question_text, popgen_generated

### Drills
- id, target_user_id, generated_for_error, problem_json
- solution_json, instructor_review_status, reviewed_by

## Error Categories

### Construction Mode
- Outgroup Misidentified
- Morphological Reversal Ignored
- Sister Taxa Swapped
- Parsimony Rule Violated

### Interpretation Mode
- Paraphyletic Misidentification
- Taxa-to-Clade Mismatch
- Polyphyletic vs Paraphyletic Confusion
- Cladogenesis Misinterpreted

## Development

To add new features or modify the system:

1. Update models in `models.py`
2. Create migration: `flask db migrate -m "Description"`
3. Apply migration: `flask db upgrade`
4. Update prompts in `prompts.py` for LLM behavior
5. Modify templates for UI changes

## Troubleshooting

### Database connection errors
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- Verify database exists: `psql -U postgres -l`

### LLM API errors
- Verify OPENROUTER_API_KEY in .env
- Check API quota at https://openrouter.ai/
- Review error logs in terminal

### Image upload failures
- Check MAX_CONTENT_LENGTH in config.py (default 50MB)
- Ensure static/uploads directory exists and is writable
- Verify image format (JPG/PNG only)

## Cost Estimation

OpenRouter API costs (as of 2024):
- Qwen-VL: ~$0.001 per image
- Llama-3.1-70B: ~$0.0005 per 1K tokens
- Expected cost per student submission: ~$0.01

## License

This project is for educational use in biology olympiad training.

## Support

For issues or questions, refer to the implementation plan in the project repository.
