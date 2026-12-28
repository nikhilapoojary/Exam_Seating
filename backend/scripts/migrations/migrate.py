from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    try:
        db.session.execute(text("ALTER TABLE TEACHER ADD COLUMN password_hash VARCHAR(255) NOT NULL DEFAULT '';"))
        print("Added password_hash to TEACHER")
    except Exception as e:
        print("TEACHER table error:", e)
        
    try:
        db.session.execute(text("ALTER TABLE ADMIN ADD COLUMN password_hash VARCHAR(255) NOT NULL DEFAULT '';"))
        print("Added password_hash to ADMIN")
    except Exception as e:
        print("ADMIN table error:", e)
        
    db.session.commit()
    print("Done")
