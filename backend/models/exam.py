from db import db

class Exam(db.Model):
    __tablename__ = 'EXAM'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject    = db.Column(db.String(50), nullable=False)
    date       = db.Column(db.Date, nullable=False)
    sem        = db.Column(db.Integer)
    branch     = db.Column(db.String(50))
    teacher_id = db.Column(db.Integer, db.ForeignKey('TEACHER.teacher_id'))

    teacher = db.relationship('Teacher')

    def to_dict(self):
        return {
            'id':         self.id,
            'subject':    self.subject,
            'date':       str(self.date),
            'sem':        self.sem,
            'branch':     self.branch,
            'teacher_id': self.teacher_id
        }