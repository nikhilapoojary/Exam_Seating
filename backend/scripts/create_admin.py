"""
One-time script to create an admin account.
Run this once, then you can delete it or keep it for future admin creation.
Usage: python create_admin.py
"""
from app import app
from models import db, Admin
from auth_utils import hash_password
import getpass

with app.app_context():
    username = input("Enter admin username: ").strip()

    existing = Admin.query.filter_by(username=username).first()
    if existing:
        print(f"Admin '{username}' already exists!")
    else:
        password = getpass.getpass("Enter admin password (hidden): ")
        confirm = getpass.getpass("Confirm password: ")

        if password != confirm:
            print("Passwords don't match. Try again.")
        elif len(password) < 8:
            print("Password must be at least 8 characters.")
        else:
            admin = Admin(
                username=username,
                password_hash=hash_password(password)
            )
            db.session.add(admin)
            db.session.commit()
            print(f"Admin '{username}' created successfully!")