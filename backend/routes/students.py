from flask import Blueprint, request, jsonify
from db import db
from models.student import Student
import pandas as pd

students_bp = Blueprint('students', __name__)

@students_bp.route('/api/students', methods=['GET'])
def get_students():
    try:
        students = Student.query.all()
        return jsonify({
            "success": True,
            "data":    [s.to_dict() for s in students],
            "total":   len(students)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@students_bp.route('/api/students/upload', methods=['POST'])
def upload_students():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files['file']

        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files allowed"}), 400

        df = pd.read_excel(file)
        df.columns = df.columns.str.lower().str.strip()

        required_cols = ['usn', 'name', 'sem', 'branch']
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            return jsonify({
                "success": False,
                "error":   f"Missing columns: {missing}. Required: {required_cols}"
            }), 400

        inserted = 0
        skipped  = 0
        for _, row in df.iterrows():
            existing = Student.query.get(str(row['usn']))
            if existing:
                skipped += 1
                continue
            student = Student(
                usn    = str(row['usn']).strip(),
                name   = str(row['name']).strip(),
                sem    = int(row['sem']),
                branch = str(row['branch']).strip()
            )
            db.session.add(student)
            inserted += 1

        db.session.commit()
        return jsonify({
            "success":  True,
            "message":  f"{inserted} students inserted, {skipped} skipped",
            "inserted": inserted,
            "skipped":  skipped
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@students_bp.route('/api/students/<usn>', methods=['DELETE'])
def delete_student(usn):
    try:
        student = Student.query.get(usn)
        if not student:
            return jsonify({"success": False, "error": "Student not found"}), 404
        db.session.delete(student)
        db.session.commit()
        return jsonify({"success": True, "message": f"Student {usn} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500