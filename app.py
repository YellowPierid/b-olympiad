import os
import json
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from flask_migrate import Migrate
from werkzeug.utils import secure_filename
from datetime import datetime
import bcrypt

from config import Config
from models import db, User, PastPaper, Submission, Drill
from ocr_pipeline import process_image, batch_process_images
from llm_client import OpenRouterClient
from embedding_service import find_similar_papers, embed_all_unembedded

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = Config.DATABASE_URL
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH

db.init_app(app)
migrate = Migrate(app, db)
llm_client = OpenRouterClient()

# Ensure upload directory exists
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# Authentication decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def instructor_only(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'instructor':
            flash('Access denied - instructor role required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def student_only(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'student':
            flash('Access denied - student role required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            if user.role == 'instructor':
                return redirect(url_for('instructor_upload'))
            else:
                return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash(f'Welcome back, {user.username}', 'success')

            if user.role == 'instructor':
                return redirect(url_for('instructor_upload'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid username or password', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

# Instructor routes
@app.route('/instructor/upload', methods=['GET', 'POST'])
@login_required
@instructor_only
def instructor_upload():
    if request.method == 'POST':
        if 'images' not in request.files:
            flash('No files uploaded', 'error')
            return redirect(request.url)

        files = request.files.getlist('images')
        uploaded_paths = []

        for file in files:
            if file and file.filename:
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                unique_filename = f"{timestamp}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                file.save(filepath)
                uploaded_paths.append(filepath)

        if uploaded_paths:
            # Process images through OCR pipeline
            results = batch_process_images(uploaded_paths)
            # Store in session for validation
            session['pending_extractions'] = results
            flash(f'Processed {len(results)} images - ready for validation', 'success')
            return redirect(url_for('instructor_validate'))

    return render_template('instructor_upload.html')

@app.route('/instructor/validate')
@login_required
@instructor_only
def instructor_validate():
    pending = session.get('pending_extractions', [])
    if not pending:
        flash('No pending extractions to validate', 'info')
        return redirect(url_for('instructor_upload'))

    current_index = request.args.get('index', 0, type=int)
    if current_index >= len(pending):
        return redirect(url_for('instructor_upload'))

    current_item = pending[current_index]
    total = len(pending)

    return render_template('instructor_validate.html',
                         item=current_item,
                         current=current_index,
                         total=total)

@app.route('/instructor/commit', methods=['POST'])
@login_required
@instructor_only
def instructor_commit():
    data = request.get_json()
    index = data.get('index', 0)

    pending = session.get('pending_extractions', [])
    if index >= len(pending):
        return jsonify({'error': 'Invalid index'}), 400

    item = pending[index]

    # Create PastPaper record
    paper = PastPaper(
        source_year=data.get('source_year', 'Unknown'),
        topic_tags=data.get('topic_tags', []),
        task_mode=data['task_mode'],
        original_image_path=item['image_path'],
        original_thai_text=data.get('thai_text', ''),
        translated_english_text=data['english_text'],
        ground_truth_json=data['ground_truth_json'],
        created_by=session['user_id']
    )

    db.session.add(paper)
    db.session.commit()

    # Remove from pending
    pending.pop(index)
    session['pending_extractions'] = pending

    return jsonify({
        'success': True,
        'remaining': len(pending),
        'paper_id': paper.id
    })

# Student routes
@app.route('/student/dashboard')
@login_required
@student_only
def student_dashboard():
    user = User.query.get(session['user_id'])

    # Get available problems
    papers = PastPaper.query.all()

    # Get user's submission history
    submissions = Submission.query.filter_by(user_id=user.id).all()
    submission_count = len(submissions)

    # Calculate progress cohort
    if submission_count < 10:
        cohort = '0-10'
    elif submission_count < 20:
        cohort = '10-20'
    elif submission_count < 50:
        cohort = '20-50'
    else:
        cohort = '50+'

    # Update user cohort if changed
    if user.cohort_group != cohort:
        user.cohort_group = cohort
        db.session.commit()

    # Check for approved drills
    approved_drills = Drill.query.filter_by(
        target_user_id=user.id,
        instructor_review_status='approved'
    ).all()

    return render_template('student_dashboard.html',
                         papers=papers,
                         submission_count=submission_count,
                         cohort=cohort,
                         drills=approved_drills)

@app.route('/student/practice/<paper_id>')
@login_required
@student_only
def student_practice(paper_id):
    paper = PastPaper.query.get_or_404(paper_id)

    # Get attempt count for this paper
    attempt_count = Submission.query.filter_by(
        user_id=session['user_id'],
        paper_id=paper_id
    ).count()

    return render_template('student_practice.html',
                         paper=paper,
                         attempt_count=attempt_count)

@app.route('/student/submit', methods=['POST'])
@login_required
@student_only
def student_submit():
    user_reasoning = request.form.get('student_logic')
    paper_id = request.form.get('paper_id')

    if not user_reasoning or not paper_id:
        flash('Missing required fields', 'error')
        return redirect(url_for('student_dashboard'))

    paper = PastPaper.query.get_or_404(paper_id)

    # Parse natural language reasoning
    parsed_tree = llm_client.parse_tree_description(user_reasoning)

    if isinstance(parsed_tree, dict) and 'error' in parsed_tree:
        flash(f'Failed to parse reasoning: {parsed_tree["error"]}', 'error')
        return redirect(url_for('student_practice', paper_id=paper_id))

    # Grade submission
    result = llm_client.grade_submission(
        mode=paper.task_mode,
        ground_truth=paper.ground_truth_json,
        user_attempt=parsed_tree
    )

    if isinstance(result, dict) and 'error' in result:
        flash(f'Grading error: {result["error"]}', 'error')
        return redirect(url_for('student_practice', paper_id=paper_id))

    # Get attempt number
    attempt_count = Submission.query.filter_by(
        user_id=session['user_id'],
        paper_id=paper_id
    ).count()

    # Create submission record
    submission = Submission(
        user_id=session['user_id'],
        paper_id=paper_id,
        user_reasoning_text=user_reasoning,
        parsed_tree_structure=parsed_tree,
        error_category=result.get('error_category'),
        critique_text=result.get('critique'),
        attempt_number=attempt_count + 1
    )

    db.session.add(submission)
    db.session.commit()

    # Trigger async popgen generation (simplified - run inline for MVP)
    if submission.error_category:
        popgen_question = llm_client.generate_popgen_question(
            error_category=submission.error_category,
            tree_context=paper.ground_truth_json
        )
        if not isinstance(popgen_question, dict) or 'error' not in popgen_question:
            submission.popgen_question_text = popgen_question
            submission.popgen_generated = True
            db.session.commit()

    # Generate a drill for this error if grading succeeded
    grading_result = result if isinstance(result, dict) and 'error_category' in result else None
    if grading_result and 'error_category' in grading_result:
        error_cat = grading_result['error_category']
        student_reasoning_text = user_reasoning
        similar = find_similar_papers(f"{error_cat} {student_reasoning_text}", top_k=3)
        past_topics = [p.topic_tags for p in PastPaper.query.limit(10).all()]
        submission_count = Submission.query.filter_by(user_id=session['user_id']).count()
        drill_result = llm_client.generate_drill(
            error_cat,
            f"{submission_count} submissions",
            past_topics,
            retrieved_papers=similar
        )
        if drill_result and isinstance(drill_result, dict) and 'problem_text' in drill_result:
            new_drill = Drill(
                target_user_id=session['user_id'],
                generated_for_error=error_cat,
                problem_json={'question': drill_result.get('problem_text', ''), 'data_structure': drill_result.get('data_structure', {})},
                solution_json=drill_result.get('solution', {}),
                instructor_review_status='approved'
            )
            db.session.add(new_drill)
            db.session.commit()

    return redirect(url_for('student_feedback', submission_id=submission.id))

@app.route('/student/feedback/<submission_id>')
@login_required
@student_only
def student_feedback(submission_id):
    submission = Submission.query.get_or_404(submission_id)

    if submission.user_id != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('student_dashboard'))

    paper = PastPaper.query.get(submission.paper_id)

    # Progressive disclosure logic
    show_full_solution = submission.attempt_number > 1

    drill = Drill.query.filter_by(target_user_id=session['user_id']).order_by(Drill.created_at.desc()).first()

    return render_template('student_feedback.html',
                         submission=submission,
                         paper=paper,
                         show_full_solution=show_full_solution,
                         drill=drill)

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


@app.route('/student/drills')
@login_required
@student_only
def student_drills():
    drills = Drill.query.filter_by(target_user_id=session['user_id']).order_by(Drill.created_at.desc()).all()
    return render_template('student_drills.html', drills=drills)


@app.route('/student/drill/<drill_id>')
@login_required
@student_only
def student_drill_detail(drill_id):
    drill = Drill.query.get_or_404(drill_id)
    if str(drill.target_user_id) != session['user_id']:
        abort(403)
    return render_template('student_drill_detail.html', drill=drill)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
