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
- Database: PostgreSQL 14+
- LLM: OpenRouter API (Qwen-VL for OCR, Llama-3.1-70B for grading)
- Frontend: HTML + Tailwind CSS (no build step)
- Auth: Session-based with role differentiation

## Installation

### Prerequisites
- Python 3.10 or higher
- PostgreSQL 14 or higher
- OpenRouter API key (get from https://openrouter.ai/)

### Windows Setup

1. Run the setup script:
```bash
setup.bat
```

2. Edit `.env` file and add your OpenRouter API key:
```
OPENROUTER_API_KEY=your_key_here
```

3. Start the application:
```bash
venv\Scripts\activate.bat
flask run
```

4. Open browser to http://localhost:5000

### Manual Setup

1. Create virtual environment:
```bash
python -m venv venv
venv\Scripts\activate.bat  # Windows
source venv/bin/activate   # Mac/Linux
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create PostgreSQL database:
```bash
psql -U postgres -c "CREATE DATABASE phylogeny_weaver;"
```

4. Copy and configure environment:
```bash
copy .env.example .env  # Windows
cp .env.example .env    # Mac/Linux
```

Edit `.env` and add your OpenRouter API key.

5. Initialize database:
```bash
flask db init
flask db migrate -m "Initial schema"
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
7. Repeat for multiple problems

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
├── models.py                 # Database models
├── llm_client.py            # OpenRouter API wrapper
├── ocr_pipeline.py          # Image processing logic
├── prompts.py               # LLM prompt templates
├── create_admin.py          # Admin account creation script
├── requirements.txt         # Python dependencies
├── setup.bat                # Windows setup script
├── .env.example             # Environment template
├── static/
│   └── uploads/             # Uploaded exam images
├── templates/
│   ├── base.html            # Base template
│   ├── login.html           # Login page
│   ├── instructor_upload.html
│   ├── instructor_validate.html
│   ├── student_dashboard.html
│   ├── student_practice.html
│   └── student_feedback.html
└── migrations/              # Database migrations
```

## Database Schema

### Users
- id, username, password_hash, role, cohort_group

### PastPapers
- id, source_year, topic_tags, task_mode, original_image_path
- original_thai_text, translated_english_text, ground_truth_json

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
