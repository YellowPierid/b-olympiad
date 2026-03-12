# Quick Start Guide

Get the Phylogeny Blindspot Weaver running in 5 minutes.

## Prerequisites Check

1. **Python 3.10+**
   ```bash
   python --version
   ```
   If not installed: https://www.python.org/downloads/

2. **PostgreSQL 14+**
   ```bash
   psql --version
   ```
   If not installed: https://www.postgresql.org/download/windows/

3. **OpenRouter API Key**
   Sign up at https://openrouter.ai/ and get your API key

## Windows Installation

### Option 1: Automated Setup (Recommended)

1. Run the setup script:
   ```bash
   setup.bat
   ```

2. Edit `.env` file:
   ```
   OPENROUTER_API_KEY=your_actual_key_here
   ```

3. Start the server:
   ```bash
   venv\Scripts\activate.bat
   flask run
   ```

4. Open browser: http://localhost:5000

### Option 2: Manual Setup

1. Create virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate.bat
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create database:
   ```bash
   psql -U postgres
   CREATE DATABASE phylogeny_weaver;
   \q
   ```

4. Create `.env` file:
   ```bash
   copy .env.example .env
   ```
   Edit `.env` and add your OpenRouter API key.

5. Initialize database:
   ```bash
   flask db init
   flask db migrate -m "Initial schema"
   flask db upgrade
   ```

6. Create test accounts:
   ```bash
   python create_admin.py
   ```

7. Start server:
   ```bash
   flask run
   ```

## First Steps

### Login Credentials

After running `create_admin.py`:
- **Instructor**: username `instructor`, password `instructor123`
- **Student**: username `student`, password `student123`

### Test the Instructor Flow

1. Log in as instructor
2. Go to Upload page
3. Upload a test exam image (JPG/PNG)
4. Wait for OCR processing
5. Review and validate extracted JSON
6. Click "Commit to Database"
7. Problem is now available for students

### Test the Student Flow

1. Log in as student
2. Click "Practice" on an available problem
3. Write your phylogenetic reasoning in the text area
4. Submit answer
5. View feedback (error category on first attempt)
6. Click "Try again" and resubmit
7. View full solution on second attempt

## Troubleshooting

### Database connection failed
```
Error: could not connect to server
```

**Fix:**
1. Start PostgreSQL service
2. Check DATABASE_URL in `.env`
3. Verify database exists: `psql -U postgres -l`

### LLM API errors
```
Error: OpenRouter API key not configured
```

**Fix:**
1. Check `.env` file has `OPENROUTER_API_KEY=...`
2. Restart Flask server after editing `.env`
3. Verify key is valid at https://openrouter.ai/

### Image upload fails
```
Error: File too large
```

**Fix:**
1. Check file size (max 50MB)
2. Ensure image is JPG or PNG
3. Verify `static/uploads` directory exists

### No problems showing for students
```
No problems available yet
```

**Fix:**
1. Log in as instructor
2. Upload and commit at least one problem
3. Refresh student dashboard

## Development Tips

### View Database Records

```bash
psql -U postgres phylogeny_weaver

# View users
SELECT username, role, cohort_group FROM users;

# View problems
SELECT source_year, task_mode FROM past_papers;

# View submissions
SELECT user_id, paper_id, error_category FROM submissions;
```

### Reset Database

```bash
# Drop and recreate
psql -U postgres
DROP DATABASE phylogeny_weaver;
CREATE DATABASE phylogeny_weaver;
\q

# Re-run migrations
flask db upgrade
python create_admin.py
```

### Check Server Logs

Flask prints all logs to terminal. Watch for:
- `[ERROR]` - Something failed
- `[SUCCESS]` - Operation completed
- `[WARN]` - Potential issue

### Test LLM Integration

```python
# In Python console
from llm_client import OpenRouterClient
client = OpenRouterClient()

# Test OCR (requires image path)
result = client.extract_ocr('test_image.jpg')
print(result)
```

## Next Steps

1. Read [README.md](README.md) for full documentation
2. Read [FOR_YELLOW.md](FOR_YELLOW.md) for architecture explanation
3. Customize error categories in `prompts.py`
4. Add your own exam images
5. Invite students to practice

## Production Deployment

For production use:

1. **Change default passwords**
   ```bash
   # In Python console with app context
   from app import app, db
   from models import User
   import bcrypt

   with app.app_context():
       user = User.query.filter_by(username='instructor').first()
       user.password_hash = bcrypt.hashpw('new_secure_password'.encode(), bcrypt.gensalt()).decode()
       db.session.commit()
   ```

2. **Use strong SECRET_KEY**
   ```bash
   # Generate random key
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Add to `.env`

3. **Enable HTTPS**
   - Use nginx or Apache as reverse proxy
   - Get SSL certificate (Let's Encrypt)

4. **Set up backups**
   ```bash
   pg_dump phylogeny_weaver > backup.sql
   ```

5. **Monitor costs**
   - Check OpenRouter usage dashboard
   - Set spending alerts

## Support

For issues:
1. Check terminal logs for error messages
2. Review [README.md](README.md) troubleshooting section
3. Check `.env` configuration
4. Verify PostgreSQL is running
5. Test OpenRouter API key

Common issues are documented in README.md and FOR_YELLOW.md.
