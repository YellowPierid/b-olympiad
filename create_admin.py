"""
Create initial admin accounts for testing
"""
import bcrypt
from app import app, db
from models import User

def create_user(username, password, role):
    """Create a user account"""
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    user = User(
        username=username,
        password_hash=password_hash,
        role=role
    )

    db.session.add(user)
    db.session.commit()
    print(f'[SUCCESS] Created {role} account: {username}')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # Create instructor account
        instructor = User.query.filter_by(username='instructor').first()
        if not instructor:
            create_user('instructor', 'instructor123', 'instructor')
        else:
            print('[INFO] Instructor account already exists')

        # Create test student account
        student = User.query.filter_by(username='student').first()
        if not student:
            create_user('student', 'student123', 'student')
        else:
            print('[INFO] Student account already exists')

        print('\n[INFO] Login credentials:')
        print('  Instructor - username: instructor, password: instructor123')
        print('  Student - username: student, password: student123')
