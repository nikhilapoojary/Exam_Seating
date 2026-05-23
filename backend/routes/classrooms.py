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

        required = ['room_number', 'total_benches', 'seats_per_bench']
        for field in required:
            if field not in data:
                return jsonify({"success": False, "error": f"Missing field: {field}"}), 400

        if data['seats_per_bench'] not in [2, 3]:
            return jsonify({"success": False, "error": "seats_per_bench must be 2 or 3"}), 400

        classroom = Classroom(
            room_number     = data['room_number'],
            total_benches   = data['total_benches'],
            seats_per_bench = data['seats_per_bench']
        )
        db.session.add(classroom)
        db.session.flush()

        for bench_num in range(1, data['total_benches'] + 1):
            for position in range(1, data['seats_per_bench'] + 1):
                seat = Seat(
                    room_id       = classroom.room_id,
                    bench_number  = bench_num,
                    seat_position = position
                )
                db.session.add(seat)

        db.session.commit()
        return jsonify({
            "success":   True,
            "message":   f"Classroom {data['room_number']} added with {data['total_benches'] * data['seats_per_bench']} seats",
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
            return jsonify({"success": False, "error": "Classroom not found"}), 404
        db.session.delete(classroom)
        db.session.commit()
        return jsonify({"success": True, "message": f"Classroom {room_id} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500