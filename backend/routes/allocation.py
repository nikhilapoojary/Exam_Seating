from flask import Blueprint, request, jsonify
from db import db
from models.student import Student
from models.exam import Exam
from models.seat import Seat
from models.seating_allocation import SeatingAllocation
import random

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

        random.shuffle(students)

        # Get seats not already used in any exam on same date
        used_seat_ids = db.session.query(SeatingAllocation.seat_id)\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == exam.date)\
            .all()
        used_seat_ids = [s[0] for s in used_seat_ids]

        available_seats = Seat.query.filter(
            Seat.seat_id.notin_(used_seat_ids)
        ).order_by(
            Seat.room_id,
            Seat.bench_number,
            Seat.seat_position
        ).all()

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