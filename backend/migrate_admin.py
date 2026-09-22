from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    try:
        db.session.execute(text("ALTER TABLE ADMIN ADD COLUMN fullname VARCHAR(100);"))
        db.session.execute(text("ALTER TABLE ADMIN ADD COLUMN email VARCHAR(100);"))
        db.session.commit()
        print("Columns 'fullname' and 'email' added to ADMIN successfully.")
    except Exception as e:
        print("Error or already exists:", e)
