from flask import Blueprint, request, jsonify
from db import db
from models.student import Student
from models.exam import Exam
from models.seat import Seat
from models.seating_allocation import SeatingAllocation
from collections import defaultdict

allocation_bp = Blueprint('allocation', __name__)

@allocation_bp.route('/api/allocation/generate', methods=['POST'])
def generate_allocation():
    try:
        data    = request.get_json()
        exam_id = data.get('exam_id')

        if not exam_id:
            return jsonify({"success": False, "error": "exam_id is required"}), 400

        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({"success": False, "error": "Exam not found"}), 404

        existing = SeatingAllocation.query.filter_by(exam_id=exam_id).first()
        if existing:
            return jsonify({
                "success": False,
                "error":   "Allocation already exists. Delete it first to regenerate."
            }), 400

        students = Student.query.filter_by(
            sem    = exam.sem,
            branch = exam.branch
        ).all()

        if not students:
            return jsonify({
                "success": False,
                "error":   f"No students found for sem={exam.sem}, branch={exam.branch}"
            }), 404

        # Sort students by USN ascending
        students = sorted(students, key=lambda s: s.usn)

        # Get seats already used on same date
        used_seat_ids = db.session.query(SeatingAllocation.seat_id)\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == exam.date)\
            .all()
        used_seat_ids = [s[0] for s in used_seat_ids]

        # Fetch available seats
        available_seats_raw = Seat.query.filter(
            Seat.seat_id.notin_(used_seat_ids)
        ).order_by(
            Seat.room_id,
            Seat.bench_number,
            Seat.seat_position
        ).all()

        # Reorder column-wise:
        # Fill seat position 1 (left column) top to bottom first,
        # then seat position 2 (right column) top to bottom
        room_seats = defaultdict(lambda: defaultdict(list))
        for seat in available_seats_raw:
            room_seats[seat.room_id][seat.seat_position].append(seat)

        available_seats = []
        for room_id in sorted(room_seats.keys()):
            positions = sorted(room_seats[room_id].keys())
            for pos in positions:
                for seat in sorted(
                    room_seats[room_id][pos],
                    key=lambda s: s.bench_number
                ):
                    available_seats.append(seat)

        if len(available_seats) < len(students):
            return jsonify({
                "success": False,
                "error":   f"Not enough seats! Students: {len(students)}, Available: {len(available_seats)}"
            }), 400

        allocations = []
        for i, student in enumerate(students):
            seat = available_seats[i]
            allocation = SeatingAllocation(
                usn     = student.usn,
                seat_id = seat.seat_id,
                exam_id = exam_id
            )
            allocations.append(allocation)

        db.session.bulk_save_objects(allocations)
        db.session.commit()

        return jsonify({
            "success":   True,
            "message":   f"Seating generated for {len(allocations)} students",
            "allocated": len(allocations)
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@allocation_bp.route('/api/allocation/<int:exam_id>', methods=['GET'])
def get_allocation(exam_id):
    try:
        allocations = SeatingAllocation.query.filter_by(exam_id=exam_id).all()
        if not allocations:
            return jsonify({
                "success": False,
                "error":   "No allocation found for this exam"
            }), 404

        return jsonify({
            "success": True,
            "data":    [a.to_dict() for a in allocations],
            "total":   len(allocations)
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@allocation_bp.route('/api/allocation/<int:exam_id>', methods=['DELETE'])
def delete_allocation(exam_id):
    try:
        deleted = SeatingAllocation.query.filter_by(exam_id=exam_id).delete()
        db.session.commit()
        return jsonify({
            "success": True,
            "message": f"Deleted {deleted} allocations for exam {exam_id}"
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500