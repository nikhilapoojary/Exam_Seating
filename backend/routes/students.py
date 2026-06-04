from flask import Blueprint, request, jsonify
import pandas as pd
from models import db, Student

students_bp = Blueprint('students', __name__)

@students_bp.route('/api/students', methods=['GET'])
def get_students():
    try:
        students = Student.query.all()
        data = [{
            "usn": s.usn,
            "name": s.name,
            "sem": s.sem,
            "branch": s.branch
        } for s in students]
        return jsonify({
            "success": True,
            "data": data,
            "total": len(data)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@students_bp.route('/api/students/upload', methods=['POST'])
def upload_students():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400
            
        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files are allowed"}), 400

        branch = request.form.get('branch')
        sem = request.form.get('sem')

        if not branch or not sem:
            return jsonify({"success": False, "error": "Branch and semester are required"}), 400
            
        try:
            sem = int(sem)
        except ValueError:
            return jsonify({"success": False, "error": "Semester must be a number"}), 400

        df = pd.read_excel(file)
        
        required_cols = ['usn', 'name']
        if not all(col in df.columns.str.lower() for col in required_cols):
            return jsonify({
                "success": False, 
                "error": "Excel file must contain 'usn' and 'name' columns"
            }), 400

        df.columns = df.columns.str.lower()

        inserted_count = 0
        skipped_count = 0
        
        existing_usns = {s.usn for s in Student.query.all()}

        for _, row in df.iterrows():
            usn = str(row['usn']).strip()
            name = str(row['name']).strip()
            
            if pd.isna(usn) or not usn or str(usn) == 'nan':
                continue
                
            if usn in existing_usns:
                skipped_count += 1
                continue
                
            new_student = Student(
                usn=usn,
                name=name,
                sem=sem,
                branch=branch
            )
            db.session.add(new_student)
            existing_usns.add(usn)
            inserted_count += 1

        db.session.commit()
        
        return jsonify({
            "success": True,
            "inserted": inserted_count,
            "skipped": skipped_count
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
        return jsonify({"success": True, "message": "Student deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
