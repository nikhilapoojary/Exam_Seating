from db import db

class Student(db.Model):
    __tablename__ = 'STUDENT'

    usn    = db.Column(db.String(20), primary_key=True)
    name   = db.Column(db.String(100), nullable=False)
    sem    = db.Column(db.Integer)
    branch = db.Column(db.String(50))

    def to_dict(self):
        return {
            'usn':    self.usn,
            'name':   self.name,
            'sem':    self.sem,
            'branch': self.branch
        }