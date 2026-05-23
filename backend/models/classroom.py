from db import db

class Classroom(db.Model):
    __tablename__ = 'CLASSROOM'

    room_id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_number     = db.Column(db.String(10), unique=True, nullable=False)
    total_benches   = db.Column(db.Integer, nullable=False)
    seats_per_bench = db.Column(db.Integer)

    seats = db.relationship('Seat', backref='classroom', cascade='all, delete')

    def to_dict(self):
        return {
            'room_id':         self.room_id,
            'room_number':     self.room_number,
            'total_benches':   self.total_benches,
            'seats_per_bench': self.seats_per_bench,
            'capacity':        self.total_benches * self.seats_per_bench
        }