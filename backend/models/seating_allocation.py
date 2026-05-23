from db import db                    # ← change this line

class SeatingAllocation(db.Model):
    __tablename__ = 'SEATING_ALLOCATION'

    allocation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    usn           = db.Column(db.String(20), db.ForeignKey('STUDENT.usn'))
    seat_id       = db.Column(db.Integer,    db.ForeignKey('SEAT.seat_id'))
    exam_id       = db.Column(db.Integer,    db.ForeignKey('EXAM.id'))

    student = db.relationship('Student')
    seat    = db.relationship('Seat')
    exam    = db.relationship('Exam')

    def to_dict(self):
        return {
            'allocation_id': self.allocation_id,
            'usn':           self.usn,
            'student_name':  self.student.name if self.student else '',
            'branch':        self.student.branch if self.student else '',
            'sem':           self.student.sem if self.student else '',
            'seat_id':       self.seat_id,
            'bench_number':  self.seat.bench_number if self.seat else '',
            'seat_position': self.seat.seat_position if self.seat else '',
            'room_id':       self.seat.room_id if self.seat else '',
            'exam_id':       self.exam_id,
            'subject':       self.exam.subject if self.exam else ''
        }