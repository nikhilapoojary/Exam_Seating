from flask import Blueprint, request, jsonify
from db import db
from models.classroom import Classroom
from models.seat import Seat

classrooms_bp = Blueprint('classrooms', __name__)

@classrooms_bp.route('/api/classrooms', methods=['GET'])
def get_classrooms():
    try:
        classrooms = Classroom.query.all()
        return jsonify({
            "success": True,
            "data":    [c.to_dict() for c in classrooms]
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route('/api/classrooms', methods=['POST'])
def add_classroom():
    try:
        data = request.get_json()

        if not data.get('room_number'):
            return jsonify({"success": False,
                            "error": "room_number is required"}), 400
        if not data.get('seats_per_bench'):
            return jsonify({"success": False,
                            "error": "seats_per_bench is required"}), 400
        if int(data['seats_per_bench']) not in [2, 3]:
            return jsonify({"success": False,
                            "error": "seats_per_bench must be 2 or 3"}), 400

        left_benches   = int(data.get('left_benches',   6))
        middle_benches = int(data.get('middle_benches', 6))
        right_benches  = int(data.get('right_benches',  6))
        seats_per_bench = int(data['seats_per_bench'])
        total_benches  = left_benches + middle_benches + right_benches

        if total_benches == 0:
            return jsonify({"success": False,
                            "error": "Total benches cannot be zero"}), 400

        classroom = Classroom(
            room_number     = str(data['room_number']).strip(),
            seats_per_bench = seats_per_bench,
            left_benches    = left_benches,
            middle_benches  = middle_benches,
            right_benches   = right_benches
        )
        db.session.add(classroom)
        db.session.flush()

        # Auto generate all seats
        for bench_num in range(1, total_benches + 1):
            for position in range(1, seats_per_bench + 1):
                seat = Seat(
                    room_id       = classroom.room_id,
                    bench_number  = bench_num,
                    seat_position = position
                )
                db.session.add(seat)

        db.session.commit()
        total_seats = total_benches * seats_per_bench
        return jsonify({
            "success":   True,
            "message":   f"Room {data['room_number']} added — {total_benches} benches × {seats_per_bench} seats = {total_seats} total seats",
            "classroom": classroom.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route('/api/classrooms/<int:room_id>', methods=['DELETE'])
def delete_classroom(room_id):
    try:
        classroom = Classroom.query.get(room_id)
        if not classroom:
            return jsonify({"success": False,
                            "error": "Classroom not found"}), 404
        db.session.delete(classroom)
        db.session.commit()
        return jsonify({"success": True,
                        "message": f"Classroom {room_id} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500