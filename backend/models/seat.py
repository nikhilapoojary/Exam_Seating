from db import db

class Seat(db.Model):
    __tablename__ = 'SEAT'

    seat_id       = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_id       = db.Column(db.Integer, db.ForeignKey('CLASSROOM.room_id'))
    bench_number  = db.Column(db.Integer, nullable=False)
    seat_position = db.Column(db.Integer)

    def to_dict(self):
        return {
            'seat_id':       self.seat_id,
            'room_id':       self.room_id,
            'bench_number':  self.bench_number,
            'seat_position': self.seat_position
        }