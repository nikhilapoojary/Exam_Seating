from db import db

class Classroom(db.Model):
    __tablename__ = 'CLASSROOM'

    room_id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_number     = db.Column(db.String(10), unique=True, nullable=False)
    seats_per_bench = db.Column(db.Integer)
    left_benches    = db.Column(db.Integer, default=6)
    middle_benches  = db.Column(db.Integer, default=6)
    right_benches   = db.Column(db.Integer, default=6)

    seats = db.relationship('Seat', backref='classroom', cascade='all, delete')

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