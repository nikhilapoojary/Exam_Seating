from app import app
from models import db, Teacher
from auth_utils import hash_password

with app.app_context():
    default_hash = hash_password('password123')
    teachers = Teacher.query.all()
    count = 0
    for t in teachers:
        if not t.password_hash or t.password_hash == '':
            t.password_hash = default_hash
            count += 1
    db.session.commit()
    print(f"Updated passwords for {count} teachers.")
