from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):
    __tablename__ = 'STUDENT'

    usn    = db.Column(db.String(20), primary_key=True)
    name   = db.Column(db.String(100), nullable=False)
    sem    = db.Column(db.Integer)
    branch = db.Column(db.String(50))

    def __init__(self, **kwargs):
        super(Student, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'usn':    self.usn,
            'name':   self.name,
            'sem':    self.sem,
            'branch': self.branch
        }


class Teacher(db.Model):
    __tablename__ = 'TEACHER'

    teacher_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def __init__(self, **kwargs):
        super(Teacher, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'teacher_id': self.teacher_id,
            'name':       self.name,
            'email':      self.email
        }

class Admin(db.Model):
    __tablename__ = 'ADMIN'

    admin_id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fullname      = db.Column(db.String(100), nullable=True)
    email         = db.Column(db.String(100), unique=True, nullable=True)
    username      = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def __init__(self, **kwargs):
        super(Admin, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'admin_id': self.admin_id,
            'fullname': self.fullname,
            'email': self.email,
            'username': self.username
        }

class Classroom(db.Model):
    __tablename__ = 'CLASSROOM'

    room_id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_number     = db.Column(db.String(10), unique=True, nullable=False)
    seats_per_bench = db.Column(db.Integer)
    left_benches    = db.Column(db.Integer, default=6)
    middle_benches  = db.Column(db.Integer, default=6)
    right_benches   = db.Column(db.Integer, default=6)

    seats = db.relationship('Seat', backref='classroom', cascade='all, delete')

    def __init__(self, **kwargs):
        super(Classroom, self).__init__(**kwargs)


    @property
    def total_benches(self):
        return (self.left_benches or 0) + (self.middle_benches or 0) + (self.right_benches or 0)

    @property
    def capacity(self):
        return self.total_benches * (self.seats_per_bench or 2)

    def to_dict(self):
        return {
            'room_id':         self.room_id,
            'room_number':     self.room_number,
            'seats_per_bench': self.seats_per_bench,
            'left_benches':    self.left_benches,
            'middle_benches':  self.middle_benches,
            'right_benches':   self.right_benches,
            'total_benches':   self.total_benches,
            'capacity':        self.capacity
        }


class Exam(db.Model):
    __tablename__ = 'EXAM'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject    = db.Column(db.String(50), nullable=False)
    date       = db.Column(db.Date, nullable=False)
    sem        = db.Column(db.Integer)
    branch     = db.Column(db.String(50))
    session    = db.Column(db.String(10))
    teacher_id = db.Column(db.Integer, db.ForeignKey('TEACHER.teacher_id'))

    teacher = db.relationship('Teacher')

    def __init__(self, **kwargs):
        super(Exam, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'id':         self.id,
            'subject':    self.subject,
            'date':       str(self.date),
            'sem':        self.sem,
            'branch':     self.branch,
            'session':    self.session,
            'teacher_id': self.teacher_id
        }


class Seat(db.Model):
    __tablename__ = 'SEAT'

    seat_id       = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_id       = db.Column(db.Integer, db.ForeignKey('CLASSROOM.room_id'))
    bench_number  = db.Column(db.Integer, nullable=False)
    seat_position = db.Column(db.Integer)

    def __init__(self, **kwargs):
        super(Seat, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'seat_id':       self.seat_id,
            'room_id':       self.room_id,
            'bench_number':  self.bench_number,
            'seat_position': self.seat_position
        }


class SeatingAllocation(db.Model):
    __tablename__ = 'SEATING_ALLOCATION'

    allocation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    usn           = db.Column(db.String(20), db.ForeignKey('STUDENT.usn'))
    seat_id       = db.Column(db.Integer,    db.ForeignKey('SEAT.seat_id'))
    exam_id       = db.Column(db.Integer,    db.ForeignKey('EXAM.id'))

    student = db.relationship('Student')
    seat    = db.relationship('Seat')
    exam    = db.relationship('Exam')

    def __init__(self, **kwargs):
        super(SeatingAllocation, self).__init__(**kwargs)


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

class InvigilationDuty(db.Model):
    __tablename__ = 'INVIGILATION_DUTY'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('TEACHER.teacher_id'))
    room_id = db.Column(db.Integer, db.ForeignKey('CLASSROOM.room_id'))
    session_key = db.Column(db.String(50)) # e.g. "2026-06-08_MN" or "GLOBAL"

    teacher = db.relationship('Teacher')
    room = db.relationship('Classroom')

    def __init__(self, **kwargs):
        super(InvigilationDuty, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'id': self.id,
            'teacher_id': self.teacher_id,
            'teacher_name': self.teacher.name if self.teacher else '',
            'room_id': self.room_id,
            'room_number': self.room.room_number if self.room else '',
            'session_key': self.session_key
        }


class TeacherLogin(db.Model):
    __tablename__ = 'TEACHER_LOGIN'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def __init__(self, **kwargs):
        super(TeacherLogin, self).__init__(**kwargs)


    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username
        }
