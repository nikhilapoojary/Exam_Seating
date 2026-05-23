from flask import Blueprint, request, jsonify
from db import db
from models.exam import Exam
import pandas as pd
from datetime import datetime

exams_bp = Blueprint('exams', __name__)

@exams_bp.route('/api/exams', methods=['GET'])
def get_exams():
    try:
        exams = Exam.query.order_by(Exam.date).all()
        return jsonify({
            "success": True,
            "data":    [e.to_dict() for e in exams]
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@exams_bp.route('/api/exams', methods=['POST'])
def add_exam():
    try:
        data = request.get_json()

        required = ['subject', 'date', 'sem', 'branch']
        for field in required:
            if field not in data:
                return jsonify({"success": False, "error": f"Missing field: {field}"}), 400

        exam = Exam(
            subject    = data['subject'],
            date       = datetime.strptime(data['date'], '%Y-%m-%d').date(),
            sem        = int(data['sem']),
            branch     = data['branch'],
            teacher_id = data.get('teacher_id', None)
        )
        db.session.add(exam)
        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Exam added successfully",
            "exam":    exam.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@exams_bp.route('/api/exams/upload', methods=['POST'])
def upload_timetable():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files['file']
        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files allowed"}), 400

        df = pd.read_excel(file)
        df.columns = df.columns.str.lower().str.strip()

        required_cols = ['subject', 'date', 'sem', 'branch']
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            return jsonify({
                "success": False,
                "error":   f"Missing columns: {missing}"
            }), 400

        inserted = 0
        for _, row in df.iterrows():
            exam = Exam(
                subject = str(row['subject']).strip(),
                date    = pd.to_datetime(row['date']).date(),
                sem     = int(row['sem']),
                branch  = str(row['branch']).strip()
            )
            db.session.add(exam)
            inserted += 1

        db.session.commit()
        return jsonify({
            "success":  True,
            "message":  f"{inserted} exams inserted",
            "inserted": inserted
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@exams_bp.route('/api/exams/<int:exam_id>', methods=['DELETE'])
def delete_exam(exam_id):
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({"success": False, "error": "Exam not found"}), 404
        db.session.delete(exam)
        db.session.commit()
        return jsonify({"success": True, "message": f"Exam {exam_id} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500