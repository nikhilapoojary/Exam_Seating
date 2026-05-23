from db import db

class Teacher(db.Model):
    __tablename__ = 'TEACHER'

    teacher_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(100), unique=True, nullable=False)
    password   = db.Column(db.String(255), nullable=False)

    def to_dict(self):
        return {
            'teacher_id': self.teacher_id,
            'name':       self.name,
            'email':      self.email
        }