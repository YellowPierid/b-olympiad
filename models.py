from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid
from pgvector.sqlalchemy import Vector

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    cohort_group = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    submissions = db.relationship('Submission', backref='user', lazy=True)
    created_papers = db.relationship('PastPaper', backref='creator', lazy=True)
    targeted_drills = db.relationship('Drill', foreign_keys='Drill.target_user_id', backref='target_user', lazy=True)
    reviewed_drills = db.relationship('Drill', foreign_keys='Drill.reviewed_by', backref='reviewer', lazy=True)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'

class PastPaper(db.Model):
    __tablename__ = 'past_papers'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_year = db.Column(db.String(50))
    topic_tags = db.Column(db.ARRAY(db.String))
    task_mode = db.Column(db.String(20), nullable=False)
    original_image_path = db.Column(db.String(500))
    original_thai_text = db.Column(db.Text)
    translated_english_text = db.Column(db.Text, nullable=False)
    ground_truth_json = db.Column(db.JSON, nullable=False)
    created_by = db.Column(db.String(36), db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    embedding_vector = db.Column(Vector(1536), nullable=True)

    submissions = db.relationship('Submission', backref='paper', lazy=True)

    def __repr__(self):
        return f'<PastPaper {self.source_year} ({self.task_mode})>'

class Submission(db.Model):
    __tablename__ = 'submissions'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    paper_id = db.Column(db.String(36), db.ForeignKey('past_papers.id'), nullable=False)
    attempt_number = db.Column(db.Integer, default=1)
    user_reasoning_text = db.Column(db.Text, nullable=False)
    parsed_tree_structure = db.Column(db.JSON)
    error_category = db.Column(db.String(100))
    critique_text = db.Column(db.Text)
    popgen_question_text = db.Column(db.Text)
    popgen_generated = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Submission {self.id} by user {self.user_id}>'

class Drill(db.Model):
    __tablename__ = 'drills'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    target_user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    generated_for_error = db.Column(db.String(100), nullable=False)
    problem_json = db.Column(db.JSON, nullable=False)
    solution_json = db.Column(db.JSON, nullable=False)
    instructor_review_status = db.Column(db.String(50), default='pending')
    reviewed_by = db.Column(db.String(36), db.ForeignKey('users.id'))
    reviewed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Drill {self.id} for error {self.generated_for_error}>'
