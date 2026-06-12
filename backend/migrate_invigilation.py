from app import app
from models import db
from sqlalchemy import text

with app.app_context():
    try:
        sql = """
        CREATE TABLE IF NOT EXISTS invigilation_duty (
            id INT NOT NULL AUTO_INCREMENT,
            teacher_id INT,
            room_id INT,
            session_key VARCHAR(50),
            PRIMARY KEY (id),
            KEY fk_invig_teacher (teacher_id),
            KEY fk_invig_room (room_id),
            CONSTRAINT fk_invig_teacher FOREIGN KEY (teacher_id) REFERENCES teacher (teacher_id),
            CONSTRAINT fk_invig_room FOREIGN KEY (room_id) REFERENCES classroom (room_id)
        )
        """
        db.session.execute(text(sql))
        db.session.commit()
        print("Table 'invigilation_duty' created successfully.")
    except Exception as e:
        print("Error creating table:", e)
