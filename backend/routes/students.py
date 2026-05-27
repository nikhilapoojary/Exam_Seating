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
        # Check for multiple files
        files = request.files.getlist('files')
        
        # Fallback to single 'file' key if present
        if not files and 'file' in request.files:
            files = [request.files['file']]
            
        if not files or len(files) == 0 or all(f.filename == '' for f in files):
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        total_inserted = 0
        total_skipped  = 0
        
        for file in files:
            if not file.filename.endswith('.xlsx'):
                return jsonify({"success": False, "error": f"Only .xlsx files allowed. Invalid file: {file.filename}"}), 400

            df = pd.read_excel(file)
            
            # Convert column names to string, lowercase, and strip whitespace
            df.columns = df.columns.astype(str).str.lower().str.strip()

            required_cols = ['usn', 'name', 'sem', 'branch']
            missing = [c for c in required_cols if c not in df.columns]
            
            if missing:
                # If headers are missing, the user likely uploaded a headerless Excel file.
                # Re-read the file without headers so we don't lose the first row of data.
                file.seek(0)
                df = pd.read_excel(file, header=None)
                if len(df.columns) >= 4:
                    df = df.iloc[:, :4] # Assume first 4 columns are usn, name, sem, branch
                    df.columns = required_cols
                else:
                    return jsonify({
                        "success": False,
                        "error":   f"File {file.filename} must have at least 4 columns (USN, Name, Sem, Branch)."
                    }), 400

            for _, row in df.iterrows():
                # Safely parse semester. If it's a string like 'Semester' (a misspelled header), skip it.
                try:
                    sem_val = int(row['sem'])
                except (ValueError, TypeError):
                    total_skipped += 1
                    continue

                existing = Student.query.get(str(row['usn']).strip())
                if existing:
                    total_skipped += 1
                    continue
                
                student = Student(
                    usn    = str(row['usn']).strip(),
                    name   = str(row['name']).strip(),
                    sem    = sem_val,
                    branch = str(row['branch']).strip()
                )
                db.session.add(student)
                total_inserted += 1

        db.session.commit()
        return jsonify({
            "success":  True,
            "message":  f"{total_inserted} students inserted, {total_skipped} skipped across {len(files)} file(s)",
            "inserted": total_inserted,
            "skipped":  total_skipped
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