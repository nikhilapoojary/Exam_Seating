from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    try:
        db.session.execute(text("ALTER TABLE EXAM ADD COLUMN session VARCHAR(10);"))
        db.session.commit()
        print("Column 'session' added successfully.")
    except Exception as e:
        print("Error or already exists:", e)
