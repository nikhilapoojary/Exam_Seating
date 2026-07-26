from flask import Blueprint, request, jsonify, send_file
from models import db, Student, Teacher, Classroom, Exam, Seat, SeatingAllocation
import pandas as pd
from datetime import datetime
from collections import defaultdict
import io
import xlsxwriter
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# =====================================================================
# Blueprints
# =====================================================================
students_bp = Blueprint('students', __name__)
classrooms_bp = Blueprint('classrooms', __name__)
exams_bp = Blueprint('exams', __name__)
allocation_bp = Blueprint('allocation', __name__)
reports_bp = Blueprint('reports', __name__)


# =====================================================================
# STUDENTS ROUTES
# =====================================================================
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
        if not all(col in df.columns.astype(str).str.lower().str.strip() for col in required_cols):
            return jsonify({
                "success": False, 
                "error": "Excel file must contain 'usn' and 'name' columns"
            }), 400

        df.columns = df.columns.astype(str).str.lower().str.strip()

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
        return jsonify({"success": True, "message": f"Student {usn} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@students_bp.route('/api/students/group', methods=['DELETE'])
def delete_student_group():
    try:
        branch = request.args.get('branch')
        sem = request.args.get('sem')
        
        if not branch or not sem:
            return jsonify({"success": False, "error": "Branch and semester are required"}), 400
            
        deleted_count = Student.query.filter_by(branch=branch, sem=sem).delete()
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": f"Successfully deleted {deleted_count} students from {branch} Sem {sem}",
            "deleted": deleted_count
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================================
# CLASSROOMS ROUTES
# =====================================================================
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


@classrooms_bp.route('/api/classrooms/upload', methods=['POST'])
def upload_classrooms():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400

        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files are allowed"}), 400

        df = pd.read_excel(file)
        df.columns = df.columns.astype(str).str.lower().str.strip()

        required_cols = ['room_number', 'left_benches', 'middle_benches', 'right_benches', 'seats_per_bench']
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            return jsonify({
                "success": False,
                "error": f"Excel must contain columns: {', '.join(required_cols)}. Missing: {', '.join(missing)}"
            }), 400

        added_count = 0
        skipped_rooms = []
        existing_room_numbers = {c.room_number for c in Classroom.query.all()}

        for _, row in df.iterrows():
            room_number = str(row['room_number']).strip()
            if not room_number or room_number == 'nan':
                continue

            if room_number in existing_room_numbers:
                skipped_rooms.append(room_number)
                continue

            try:
                left = int(row['left_benches'])
                middle = int(row['middle_benches'])
                right = int(row['right_benches'])
                spb = int(row['seats_per_bench'])
            except (ValueError, TypeError):
                skipped_rooms.append(room_number)
                continue

            if spb not in [2, 3]:
                skipped_rooms.append(room_number)
                continue

            total_benches = left + middle + right
            if total_benches == 0:
                skipped_rooms.append(room_number)
                continue

            classroom = Classroom(
                room_number=room_number,
                seats_per_bench=spb,
                left_benches=left,
                middle_benches=middle,
                right_benches=right
            )
            db.session.add(classroom)
            db.session.flush()

            for bench_num in range(1, total_benches + 1):
                for position in range(1, spb + 1):
                    db.session.add(Seat(
                        room_id=classroom.room_id,
                        bench_number=bench_num,
                        seat_position=position
                    ))

            existing_room_numbers.add(room_number)
            added_count += 1

        db.session.commit()

        message = f"{added_count} classroom(s) added successfully!"
        if skipped_rooms:
            message += f" Skipped {len(skipped_rooms)} room(s) (duplicate or invalid data): {', '.join(skipped_rooms)}"

        return jsonify({"success": True, "message": message, "added": added_count})

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
        
@classrooms_bp.route('/api/classrooms', methods=['POST'])
def add_classroom():
    try:
        data = request.get_json()

        if not data.get('room_number'):
            return jsonify({"success": False, "error": "room_number is required"}), 400
        if not data.get('seats_per_bench'):
            return jsonify({"success": False, "error": "seats_per_bench is required"}), 400
        if int(data['seats_per_bench']) not in [2, 3]:
            return jsonify({"success": False, "error": "seats_per_bench must be 2 or 3"}), 400

        left_benches   = int(data.get('left_benches',   6))
        middle_benches = int(data.get('middle_benches', 6))
        right_benches  = int(data.get('right_benches',  6))
        seats_per_bench = int(data['seats_per_bench'])
        total_benches  = left_benches + middle_benches + right_benches

        if total_benches == 0:
            return jsonify({"success": False, "error": "Total benches cannot be zero"}), 400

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
            return jsonify({"success": False, "error": "Classroom not found"}), 404
            
        # Manually clear dependent entries to prevent foreign key errors
        seat_ids = [s.seat_id for s in Seat.query.filter_by(room_id=room_id).all()]
        if seat_ids:
            from models import SeatingAllocation, InvigilationDuty
            SeatingAllocation.query.filter(SeatingAllocation.seat_id.in_(seat_ids)).delete(synchronize_session=False)
        from models import InvigilationDuty
        InvigilationDuty.query.filter_by(room_id=room_id).delete(synchronize_session=False)
        db.session.flush()

        db.session.delete(classroom)
        db.session.commit()
        return jsonify({"success": True, "message": f"Classroom {room_id} deleted"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


@classrooms_bp.route('/api/classrooms/<int:room_id>', methods=['PUT'])
def update_classroom(room_id):
    try:
        data = request.json
        classroom = Classroom.query.get(room_id)
        if not classroom:
            return jsonify({"success": False, "error": "Classroom not found"}), 404
            
        if 'room_number' in data:
            classroom.room_number = data['room_number']
        
        recreate_seats = False
        if any(k in data for k in ['left_benches', 'middle_benches', 'right_benches', 'seats_per_bench']):
            if 'left_benches' in data: classroom.left_benches = int(data['left_benches'])
            if 'middle_benches' in data: classroom.middle_benches = int(data['middle_benches'])
            if 'right_benches' in data: classroom.right_benches = int(data['right_benches'])
            if 'seats_per_bench' in data: classroom.seats_per_bench = int(data['seats_per_bench'])
            recreate_seats = True

        total_benches = (classroom.left_benches or 0) + (classroom.middle_benches or 0) + (classroom.right_benches or 0)


        if recreate_seats:
            # Manually clear dependent entries to prevent foreign key errors
            seat_ids = [s.seat_id for s in Seat.query.filter_by(room_id=classroom.room_id).all()]
            if seat_ids:
                from models import SeatingAllocation
                SeatingAllocation.query.filter(SeatingAllocation.seat_id.in_(seat_ids)).delete(synchronize_session=False)
            from models import InvigilationDuty
            InvigilationDuty.query.filter_by(room_id=classroom.room_id).delete(synchronize_session=False)
            db.session.flush()

            # Delete existing seats
            Seat.query.filter_by(room_id=classroom.room_id).delete()
            db.session.flush()
            # Create new seats
            for bench_num in range(1, total_benches + 1):
                for position in range(1, classroom.seats_per_bench + 1):
                    seat = Seat(
                        room_id       = classroom.room_id,
                        bench_number  = bench_num,
                        seat_position = position
                    )
                    db.session.add(seat)

        db.session.commit()
        return jsonify({
            "success": True,
            "message": f"Classroom {classroom.room_number} updated",
            "classroom": classroom.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================================
# EXAMS ROUTES
# =====================================================================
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
            session    = data.get('session', 'FN'),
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


@exams_bp.route('/api/exams/<int:exam_id>', methods=['PUT'])
def update_exam(exam_id):
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({"success": False, "error": "Exam not found"}), 404
        
        data = request.get_json()
        if 'sem' in data:
            # Set to integer or None
            exam.sem = int(data['sem']) if data['sem'] is not None else None
        if 'subject' in data:
            exam.subject = data['subject']
        if 'date' in data:
            exam.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        if 'session' in data:
            exam.session = data['session']
        if 'branch' in data:
            exam.branch = data['branch']
            
        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Exam updated successfully",
            "exam": exam.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500



def parse_subjects_cell(cell_value):
    results = []
    if not cell_value or str(cell_value).strip() == '' or str(cell_value) == 'nan':
        return results
    
    # Split by comma that is outside brackets
    parts = []
    current = ''
    depth = 0
    for char in str(cell_value):
        if char == '(':
            depth += 1
            current += char
        elif char == ')':
            depth -= 1
            current += char
        elif char == ',' and depth == 0:
            parts.append(current.strip())
            current = ''
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    
    # Parse each part
    for part in parts:
        part = part.strip()
        if '(' in part and ')' in part:
            subject_name = part[:part.index('(')].strip()
            branches_str = part[part.index('(')+1:part.index(')')].strip()
            branches = [b.strip() for b in branches_str.split(',')]
        else:
            subject_name = part.strip()
            branches = ['ALL']
        
        if subject_name:
            results.append({
                'subject': subject_name,
                'branches': branches
            })
    
    return results


@exams_bp.route('/api/exams/upload', methods=['POST'])
def upload_timetable():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files['file']
        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files allowed"}), 400

        # Read Excel with pandas, no header assumption
        df = pd.read_excel(file, header=None)
        
        inserted = 0

        import re
        sem_val = None
        # Extract semester from anywhere in the document (usually at the top)
        for i in range(min(10, len(df))):
            for j in range(len(df.columns)):
                cell_val = str(df.iloc[i, j]).strip().upper()
                if cell_val != 'NAN' and 'SEM' in cell_val:
                    match = re.search(r'SEM\s*=?\s*(\d+)', cell_val)
                    if match:
                        sem_val = int(match.group(1))
                        break
            if sem_val is not None:
                break
        
        # Row 1 is the header row, skip it (from row 2 onwards)
        for index, row in df.iloc[1:].iterrows():
            date_val = None
            
            if isinstance(row[0], (datetime, pd.Timestamp)):
                date_val = row[0].date() if hasattr(row[0], 'date') else row[0]
            else:
                date_str = str(row[0]).strip()
                if pd.isna(date_str) or date_str == '' or date_str == 'nan':
                    continue
                # Try parsing different formats
                for fmt in ('%d-%m-%Y', '%Y-%m-%d', '%Y/%m/%d', '%d/%m/%Y'):
                    try:
                        clean_str = date_str[:10].strip()
                        date_val = datetime.strptime(clean_str, fmt).date()
                        break
                    except ValueError:
                        pass
                if date_val is None:
                    continue # Skip if date cannot be parsed

            fn_cell = row[1] if len(row) > 1 else None
            an_cell = row[2] if len(row) > 2 else None
            
            # Process FN session
            fn_subjects = parse_subjects_cell(fn_cell)
            for item in fn_subjects:
                for branch in item['branches']:
                    exam = Exam(
                        subject=item['subject'],
                        date=date_val,
                        sem=sem_val,
                        branch=branch,
                        session='FN'
                    )
                    db.session.add(exam)
                    inserted += 1
                    
            # Process AN session
            an_subjects = parse_subjects_cell(an_cell)
            for item in an_subjects:
                for branch in item['branches']:
                    exam = Exam(
                        subject=item['subject'],
                        date=date_val,
                        sem=sem_val,
                        branch=branch,
                        session='AN'
                    )
                    db.session.add(exam)
                    inserted += 1

        db.session.commit()
        return jsonify({
            "success":  True,
            "message":  f"Timetable uploaded successfully! {inserted} exam entries created.",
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

@exams_bp.route('/api/exams/sem/<int:sem>', methods=['DELETE'])
def delete_exams_by_sem(sem):
    try:
        branch = request.args.get('branch')
        query = Exam.query.filter_by(sem=sem)
        if branch and branch != 'ALL':
            query = query.filter_by(branch=branch)
            
        exams = query.all()
        if not exams:
            return jsonify({"success": False, "error": f"No exams found for Sem {sem}" + (f" and Branch {branch}" if branch and branch != 'ALL' else "")}), 404
            
        exam_ids = [e.id for e in exams]
        from models import SeatingAllocation
        SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).delete(synchronize_session=False)
        
        # We delete exams directly instead of using query.delete() since query.delete() doesn't cleanly handle complex filtered queries
        deleted_count = len(exams)
        for e in exams:
            db.session.delete(e)
            
        db.session.commit()
        
        msg = f"Successfully deleted {deleted_count} exams for Sem {sem}"
        if branch and branch != 'ALL':
            msg += f" (Branch: {branch})"
            
        return jsonify({"success": True, "message": msg})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================================
# ALLOCATION ROUTES
# =====================================================================
def interleave_students_by_subject(subject_to_students):
    # Sort groups by count of students descending
    groups = []
    for sub, st_list in subject_to_students.items():
        if st_list:
            st_list_sorted = sorted(st_list, key=lambda s: s.usn)
            groups.append([sub, st_list_sorted])
            
    interleaved = []
    prev_sub = None
    
    while True:
        # Sort groups by remaining count of students descending
        groups.sort(key=lambda g: len(g[1]), reverse=True)
        
        # Find the first group that has students and whose subject is not prev_sub
        selected_group = None
        for g in groups:
            if len(g[1]) > 0 and g[0] != prev_sub:
                selected_group = g
                break
                
        if not selected_group:
            # Check if there are any students left at all
            leftover_exists = any(len(g[1]) > 0 for g in groups)
            if not leftover_exists:
                break
            else:
                # We have students left, but they all have the same subject as prev_sub!
                # Place them even with conflict
                for g in groups:
                    if len(g[1]) > 0:
                        interleaved.append(g[1].pop(0))
                        break
                continue
                
        # Pop student
        student = selected_group[1].pop(0)
        interleaved.append(student)
        prev_sub = selected_group[0]
        
    return interleaved


@allocation_bp.route('/api/allocation/generate', methods=['POST'])
def generate_allocation():
    try:
        data = request.get_json()
        date_str = data.get('date')
        session = data.get('session')
        mix_sems = data.get('mix_sems', True)

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        exams = Exam.query.filter_by(date=date_val, session=session).all()
        if not exams:
            return jsonify({"success": False, "error": "No exams scheduled for this date and session."}), 404

        # Check if any exam has sem = None
        exams_missing_sem = [e.subject for e in exams if e.sem is None]
        if exams_missing_sem:
            return jsonify({
                "success": False,
                "error": f"Some exams in this session do not have a semester assigned: {', '.join(set(exams_missing_sem))}. Please set the semester on the Exams page first."
            }), 400

        # Match students to exams in this session
        exam_to_students = defaultdict(list)
        matched_student_usns = set()

        # 1. Exact match by branch
        for exam in exams:
            st_list = Student.query.filter_by(sem=exam.sem, branch=exam.branch).all()
            for s in st_list:
                exam_to_students[exam.id].append(s)
                matched_student_usns.add(s.usn)

        # 2. Dynamic fallback matching for unmatched branches
        # Identify semesters in this session
        all_sems = set(e.sem for e in exams if e.sem is not None)
        unmatched_students = Student.query.filter(
            Student.sem.in_(all_sems),
            ~Student.usn.in_(matched_student_usns)
        ).all()

        # Identify exams that have 0 students matched
        unmatched_exams = [e for e in exams if len(exam_to_students[e.id]) == 0]

        if unmatched_students and unmatched_exams:
            # Group unmatched students by branch
            unmatched_by_branch = defaultdict(list)
            for s in unmatched_students:
                unmatched_by_branch[s.branch].append(s)

            # Map unmatched branch student groups to the unmatched exams
            for branch, st_list in unmatched_by_branch.items():
                sem_val = st_list[0].sem
                # Find an unmatched exam with the same semester, or fallback
                target_exam = next((e for e in unmatched_exams if e.sem == sem_val), unmatched_exams[0])
                for s in st_list:
                    exam_to_students[target_exam.id].append(s)

        # Count total students allocated
        total_needed = sum(len(st_list) for st_list in exam_to_students.values())
        if total_needed == 0:
            return jsonify({"success": False, "error": "No students found for these exams."}), 404

        unique_subjects = set(e.subject for e in exams)

        # Delete any existing seating allocations for this session's exams
        exam_ids = [e.id for e in exams]
        SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).delete(synchronize_session=False)
        db.session.commit()

        # Fetch available blocks across all classrooms
        classrooms = Classroom.query.order_by(Classroom.room_number).all()
        available_blocks = []

        for room in classrooms:
            seats = Seat.query.filter_by(room_id=room.room_id).all()
            seat_map = {(s.bench_number, s.seat_position): s for s in seats}

            L = room.left_benches or 0
            M = room.middle_benches or 0
            R = room.right_benches or 0
            spb = room.seats_per_bench or 2
            
            # Left block
            left_block = []
            for b in range(1, L + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: left_block.append(bench_seats)
            if left_block: available_blocks.append(left_block)

            # Middle block
            mid_block = []
            for b in range(L + 1, L + M + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: mid_block.append(bench_seats)
            if mid_block: available_blocks.append(mid_block)

            # Right block
            right_block = []
            for b in range(L + M + 1, L + M + R + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: right_block.append(bench_seats)
            if right_block: available_blocks.append(right_block)

        # Check total capacity
        total_available = sum(len(bench) for block in available_blocks for bench in block)
        if total_needed > total_available:
            return jsonify({
                "success": False,
                "error": f"Not enough seats! Students: {total_needed}, Available: {total_available}"
            }), 400

        allocations_to_save = []
        block_idx = 0
        
        # Group exams by semester
        sems = sorted(list(set(e.sem for e in exams if e.sem is not None)))
        
        if mix_sems:
            # Process all exams together
            process_groups = [(None, exams)]
        else:
            # Process each semester separately
            process_groups = [(sem, [e for e in exams if e.sem == sem]) for sem in sems]
            
        for sem_key, group_exams in process_groups:
            students_by_group = defaultdict(list)
            student_details = {} # usn -> (exam_id, subject)
            group_to_subject = {}
            
            for exam in group_exams:
                st_list = exam_to_students[exam.id]
                for s in st_list:
                    group_key = (s.sem, s.branch)
                    students_by_group[group_key].append(s)
                    student_details[s.usn] = (exam.id, exam.subject)
                    group_to_subject[group_key] = exam.subject

            # Sort students in each group by USN sequentially
            for group_key in students_by_group:
                students_by_group[group_key].sort(key=lambda s: s.usn)

            previous_block_last_group = None
            previous_room_id = None
            room_pattern = None

            while block_idx < len(available_blocks) and sum(len(lst) for lst in students_by_group.values()) > 0:
                block = available_blocks[block_idx]
                block_idx += 1
                if not block: continue
                
                room_id = block[0][0].room_id if block[0] and block[0][0] else None
                if room_id != previous_room_id:
                    previous_block_last_group = None
                    room_pattern = None
                
                # Find the max seats per bench in this block
                max_spb = max(len(bench) for bench in block)
                
                if room_pattern is None:
                    active_branches = [None] * max_spb
                else:
                    active_branches = list(room_pattern)[:max_spb]
                    while len(active_branches) < max_spb:
                        active_branches.append(None)
                
                def get_next_largest_group(col_idx):
                    if max_spb == 3 and col_idx == 2:
                        if active_branches[0] is not None and len(students_by_group[active_branches[0]]) > 0:
                            return active_branches[0]
                            
                    active_classes = set(g for g in active_branches if g is not None)
                    active_subjects = set(group_to_subject[g] for g in active_classes)
                    
                    avoid_adjacent_classes = []
                    if col_idx > 0 and active_branches[col_idx - 1] is not None:
                        avoid_adjacent_classes.append(active_branches[col_idx - 1])
                    if col_idx == 0 and previous_block_last_group is not None:
                        avoid_adjacent_classes.append(previous_block_last_group)
                        
                    avoid_adjacent_subjects = set(group_to_subject[g] for g in avoid_adjacent_classes)

                    valid_groups = {g: st_list for g, st_list in students_by_group.items() if len(st_list) > 0}
                    if not valid_groups:
                        return None
                        
                    # Priority: Different exam and different class
                    available_groups = {g: st_list for g, st_list in valid_groups.items() if group_to_subject[g] not in active_subjects and g not in active_classes}
                    
                    if not available_groups:
                        # Fallback 1: Allow same exam, but different class
                        available_groups = {g: st_list for g, st_list in valid_groups.items() if g not in active_classes}
                        
                    if not available_groups:
                        # Fallback 2: Allow same class
                        available_groups = {g: st_list for g, st_list in valid_groups.items()}
                        
                    if not available_groups:
                        return None
                        
                    best_group = None
                    max_len = -1
                    
                    # Priority 1: Different exam and different class from adjacent block
                    for g, st_list in available_groups.items():
                        if group_to_subject[g] not in avoid_adjacent_subjects and g not in avoid_adjacent_classes:
                            if len(st_list) > max_len:
                                max_len = len(st_list)
                                best_group = g
                                
                    # Priority 2: Fallback (can be same exam/class as adjacent block, but still different from bench)
                    if best_group is None:
                        for g, st_list in available_groups.items():
                            if len(st_list) > max_len:
                                max_len = len(st_list)
                                best_group = g
                                
                    return best_group

                for p in range(max_spb):
                    if active_branches[p] is None:
                        active_branches[p] = get_next_largest_group(p)

                for bench in block:
                    for p in range(len(bench)):
                        seat = bench[p]
                        
                        if active_branches[p] is None or len(students_by_group[active_branches[p]]) == 0:
                            active_branches[p] = None
                            active_branches[p] = get_next_largest_group(p)
                            
                        group_to_use = active_branches[p]

                        if group_to_use is not None and len(students_by_group[group_to_use]) > 0:
                            student = students_by_group[group_to_use].pop(0)
                            exam_id, subject = student_details[student.usn]
                            allocations_to_save.append(SeatingAllocation(
                                usn=student.usn,
                                seat_id=seat.seat_id,
                                exam_id=exam_id
                            ))
                            
                previous_block_last_group = active_branches[-1] if max_spb > 0 else None
                previous_room_id = room_id
                room_pattern = list(active_branches)

        db.session.bulk_save_objects(allocations_to_save)
        db.session.commit()
        
        total_allocated = len(allocations_to_save)

        # Check for rooms with less than 15 students
        room_counts = defaultdict(int)
        for alloc in allocations_to_save:
            # Get the room_id from the seat using the available_blocks mapping or query
            # Wait, alloc doesn't have room_id directly but we can map seat_id -> room_id
            pass
        seat_ids = [a.seat_id for a in allocations_to_save]
        seats_assigned = Seat.query.filter(Seat.seat_id.in_(seat_ids)).all()
        for s in seats_assigned:
            room_counts[s.room_id] += 1
            
        low_count_rooms = [r for r, count in room_counts.items() if count < 15]
        warning_msg = None
        
        if total_allocated < total_needed:
            warning_msg = f"Only {total_allocated} out of {total_needed} students could be allocated. You need more rooms or more subjects to interleave properly without putting the same exam on the same bench."
        elif low_count_rooms:
            room_objs = Classroom.query.filter(Classroom.room_id.in_(low_count_rooms)).all()
            r_nums = [r.room_number for r in room_objs]
            warning_msg = f"Rooms {', '.join(r_nums)} have fewer than 15 students. Do you want to add extra benches to any of the classes?"

        return jsonify({
            "success": True,
            "message": f"Seating arrangement generated for {len(allocations_to_save)} students.",
            "allocated": len(allocations_to_save),
            "conflicts": 0,
            "warning": warning_msg
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


@allocation_bp.route('/api/allocation/session', methods=['GET'])
def get_session_allocation():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == date_val, Exam.session == session)\
            .all()

        data = []
        for a in allocations:
            data.append({
                'allocation_id': a.allocation_id,
                'usn': a.usn,
                'student_name': a.student.name if a.student else '',
                'branch': a.student.branch if a.student else '',
                'sem': a.student.sem if a.student else '',
                'seat_id': a.seat_id,
                'bench_number': a.seat.bench_number if a.seat else '',
                'seat_position': a.seat.seat_position if a.seat else '',
                'room_id': a.seat.room_id if a.seat else '',
                'room_number': a.seat.classroom.room_number if (a.seat and a.seat.classroom) else '',
                'exam_id': a.exam_id,
                'subject': a.exam.subject if a.exam else ''
            })

        # Get seats in the rooms of these allocations
        room_ids = list(set(a.seat.room_id for a in allocations if a.seat))
        seats_data = []
        if room_ids:
            all_seats = Seat.query.filter(Seat.room_id.in_(room_ids)).all()
            seats_data = [{
                'seat_id': s.seat_id,
                'room_id': s.room_id,
                'bench_number': s.bench_number,
                'seat_position': s.seat_position
            } for s in all_seats]

        return jsonify({
            "success": True,
            "data": data,
            "seats": seats_data,
            "total": len(data)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@allocation_bp.route('/api/allocation/move', methods=['PUT'])
def move_allocation():
    try:
        data = request.get_json()
        allocation_id = data.get('allocation_id')
        target_seat_id = data.get('target_seat_id')

        if not allocation_id or not target_seat_id:
            return jsonify({"success": False, "error": "allocation_id and target_seat_id are required"}), 400

        alloc = SeatingAllocation.query.get(allocation_id)
        if not alloc:
            return jsonify({"success": False, "error": "Allocation not found"}), 404

        old_seat_id = alloc.seat_id

        # Check if the target seat is already occupied
        target_alloc = SeatingAllocation.query.filter_by(seat_id=target_seat_id).first()

        if target_alloc and target_alloc.allocation_id != alloc.allocation_id:
            # Swap seats using a temporary NULL to avoid unique constraint violation
            # Step 1: move alloc to a temporary non-existent seat (-1) to free old_seat_id
            alloc.seat_id = None
            db.session.flush()
            # Step 2: move target to old seat
            target_alloc.seat_id = old_seat_id
            db.session.flush()
            # Step 3: move alloc to target seat
            alloc.seat_id = target_seat_id
        else:
            # Move to empty seat
            alloc.seat_id = target_seat_id

        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Seating arrangement updated successfully."
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


@allocation_bp.route('/api/allocation/session', methods=['DELETE'])
def delete_session_allocation():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        exams = Exam.query.filter_by(date=date_val, session=session).all()
        exam_ids = [e.id for e in exams]

        if exam_ids:
            deleted = SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).delete(synchronize_session=False)
            db.session.commit()
            return jsonify({
                "success": True,
                "message": f"Deleted {deleted} allocations for this session."
            })
        else:
            return jsonify({
                "success": True,
                "message": "No allocations to delete for this session."
            })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500



# =====================================================================
# REPORTS ROUTES
# =====================================================================
def generate_excel_workbook(date_str, session, allocations, global_mode=False):
    # Group allocations by room_id
    room_allocations = defaultdict(list)
    for a in allocations:
        if a.seat:
            room_allocations[a.seat.room_id].append(a)

    room_ids = list(room_allocations.keys())
    classrooms = Classroom.query.filter(Classroom.room_id.in_(room_ids)).order_by(Classroom.room_number).all()

    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})

    branch_colors = {
        'CSE': '#e6f7ff',
        'CSBS': '#f6ffed',
        'AIML': '#fff7e6',
        'CSDS': '#f9f0ff',
        'ISE': '#fff0f6',
        'ECE': '#fcffe6',
        'ME': '#f5f5f5',
        'CV': '#fff2e8'
    }

    title_fmt = workbook.add_format({
        'bold': True,
        'font_size': 11,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#001529',
        'font_color': 'white',
        'border': 1
    })

    left_hdr_fmt = workbook.add_format({
        'bold': True,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#bae7ff',
        'border': 1,
        'font_size': 10
    })

    mid_hdr_fmt = workbook.add_format({
        'bold': True,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#d9f7be',
        'border': 1,
        'font_size': 10
    })

    right_hdr_fmt = workbook.add_format({
        'bold': True,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#ffe7ba',
        'border': 1,
        'font_size': 10
    })

    label_fmt = workbook.add_format({
        'bold': True,
        'align': 'center',
        'valign': 'vcenter',
        'bg_color': '#fafafa',
        'border': 1,
        'font_size': 9
    })

    empty_fmt = workbook.add_format({
        'align': 'center',
        'valign': 'vcenter',
        'font_color': '#808080',
        'border': 1,
        'font_size': 9
    })

    seat_formats = {}
    def get_seat_format(branch):
        if branch not in seat_formats:
            bg = branch_colors.get(branch, '#ffffff')
            seat_formats[branch] = workbook.add_format({
                'border': 1,
                'align': 'center',
                'valign': 'vcenter',
                'text_wrap': True,
                'bg_color': bg,
                'font_size': 9
            })
        return seat_formats[branch]

    for classroom in classrooms:
        worksheet = workbook.add_worksheet(f"Room {classroom.room_number}")
        L = classroom.left_benches or 0
        M = classroom.middle_benches or 0
        R = classroom.right_benches or 0
        spb = classroom.seats_per_bench or 2
        max_benches = max(L, M, R)

        alloc_map = {}
        for a in room_allocations[classroom.room_id]:
            if a.seat:
                alloc_map[(a.seat.bench_number, a.seat.seat_position)] = a

        # Set column widths
        worksheet.set_column(0, 0, 8) # Left Label
        for col in range(1, spb + 1):
            worksheet.set_column(col, col, 20) # Left Seats
        worksheet.set_column(spb + 1, spb + 1, 3) # Spacer 1
        worksheet.set_column(spb + 2, spb + 2, 8) # Middle Label
        for col in range(spb + 3, 2 * spb + 3):
            worksheet.set_column(col, col, 20) # Middle Seats
        worksheet.set_column(2 * spb + 3, 2 * spb + 3, 3) # Spacer 2
        worksheet.set_column(2 * spb + 4, 2 * spb + 4, 8) # Right Label
        for col in range(2 * spb + 5, 3 * spb + 5):
            worksheet.set_column(col, col, 20) # Right Seats

        # Set Row Heights
        worksheet.set_row(0, 28)
        worksheet.set_row(1, 20)

        # Write Title Row
        title_text = f"Room Number: {classroom.room_number}  |  Session: {date_str} ({session})  |  Total Allocated: {len(room_allocations[classroom.room_id])}"
        worksheet.merge_range(0, 0, 0, 3 * spb + 4, title_text, title_fmt)

        # Write Section Headers
        worksheet.merge_range(1, 0, 1, spb, "COLUMN 1 (Left)", left_hdr_fmt)
        worksheet.write(1, spb + 1, "", empty_fmt)
        worksheet.merge_range(1, spb + 2, 1, 2 * spb + 2, "COLUMN 2 (Middle)", mid_hdr_fmt)
        worksheet.write(1, 2 * spb + 3, "", empty_fmt)
        worksheet.merge_range(1, 2 * spb + 4, 1, 3 * spb + 4, "COLUMN 3 (Right)", right_hdr_fmt)

        # Write data rows
        for i in range(max_benches):
            row_idx = 2 + i
            worksheet.set_row(row_idx, 36)

            # LEFT
            b_left = i + 1
            if b_left <= L:
                worksheet.write(row_idx, 0, f"B{b_left}", label_fmt)
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_left, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        text_val = f"{a.usn}\n{subj_text}"
                        worksheet.write(row_idx, pos, text_val, get_seat_format(a.student.branch if a.student else None))
                    else:
                        worksheet.write(row_idx, pos, "---", empty_fmt)
            else:
                worksheet.write(row_idx, 0, "", empty_fmt)
                for pos in range(1, spb + 1):
                    worksheet.write(row_idx, pos, "", empty_fmt)

            # Spacer 1
            worksheet.write(row_idx, spb + 1, "", empty_fmt)

            # MIDDLE
            b_mid = L + i + 1
            if i < M:
                worksheet.write(row_idx, spb + 2, f"B{b_mid}", label_fmt)
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_mid, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        text_val = f"{a.usn}\n{subj_text}"
                        worksheet.write(row_idx, spb + 2 + pos, text_val, get_seat_format(a.student.branch if a.student else None))
                    else:
                        worksheet.write(row_idx, spb + 2 + pos, "---", empty_fmt)
            else:
                worksheet.write(row_idx, spb + 2, "", empty_fmt)
                for pos in range(1, spb + 1):
                    worksheet.write(row_idx, spb + 2 + pos, "", empty_fmt)

            # Spacer 2
            worksheet.write(row_idx, 2 * spb + 3, "", empty_fmt)

            # RIGHT
            b_right = L + M + i + 1
            if i < R:
                worksheet.write(row_idx, 2 * spb + 4, f"B{b_right}", label_fmt)
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_right, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        text_val = f"{a.usn}\n{subj_text}"
                        worksheet.write(row_idx, 2 * spb + 4 + pos, text_val, get_seat_format(a.student.branch if a.student else None))
                    else:
                        worksheet.write(row_idx, 2 * spb + 4 + pos, "---", empty_fmt)
            else:
                worksheet.write(row_idx, 2 * spb + 4, "", empty_fmt)
                for pos in range(1, spb + 1):
                    worksheet.write(row_idx, 2 * spb + 4 + pos, "", empty_fmt)

    workbook.close()
    output.seek(0)
    return output

@reports_bp.route('/api/reports/session/excel', methods=['GET'])
def download_session_excel():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == date_val, Exam.session == session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found for this session."}), 404

        output = generate_excel_workbook(date_str, session, allocations, global_mode=False)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.xlsx"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500



def append_session_pdf_story(date_str, session, allocations, story, styles, global_mode=False):
    room_allocations = defaultdict(list)
    for a in allocations:
        if a.seat:
            room_allocations[a.seat.room_id].append(a)

    room_ids = list(room_allocations.keys())
    classrooms = Classroom.query.filter(Classroom.room_id.in_(room_ids)).order_by(Classroom.room_number).all()

    title_style = styles['Title']
    title_style.fontSize = 16
    title_style.leading = 20
    title_style.alignment = 1

    sub_style = styles['Normal']
    sub_style.fontSize = 10
    sub_style.leading = 13
    sub_style.alignment = 1

    cell_style = ParagraphStyle(
        'GridCell',
        parent=styles['Normal'],
        fontSize=7,
        leading=8,
        alignment=1 # Center
    )

    for idx, classroom in enumerate(classrooms):
        # Header
        story.append(Paragraph(f"<b>Room Number: {classroom.room_number}</b>", title_style))
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"Session: {date_str} ({session})", sub_style))
        story.append(Spacer(1, 4))
        
        # Show subjects in this room
        if global_mode:
            room_exams = {f"{a.student.branch} Sem {a.student.sem}" for a in room_allocations[classroom.room_id] if a.student}
        else:
            room_exams = {a.exam.subject for a in room_allocations[classroom.room_id] if a.exam}
        story.append(Paragraph(f"Subjects: {', '.join(sorted(room_exams))} | Total allocated: {len(room_allocations[classroom.room_id])}", sub_style))
        story.append(Spacer(1, 10))

        # Visual Grid
        L = classroom.left_benches or 0
        M = classroom.middle_benches or 0
        R = classroom.right_benches or 0
        spb = classroom.seats_per_bench or 2
        max_benches = max(L, M, R)

        alloc_map = {}
        for a in room_allocations[classroom.room_id]:
            if a.seat:
                alloc_map[(a.seat.bench_number, a.seat.seat_position)] = a

        # Create Table Data
        # Header Row
        header_row = []
        header_row.append("COLUMN 1 (Left)")
        for _ in range(spb):
            header_row.append("")
        header_row.append("") # Spacer
        header_row.append("COLUMN 2 (Middle)")
        for _ in range(spb):
            header_row.append("")
        header_row.append("") # Spacer
        header_row.append("COLUMN 3 (Right)")
        for _ in range(spb):
            header_row.append("")

        table_data = [header_row]

        for i in range(max_benches):
            row_cells = []

            # LEFT
            b_left = i + 1
            if b_left <= L:
                row_cells.append(f"B{b_left}")
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_left, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        display_text = f"<b>{a.usn}</b><br/>{subj_text}"
                        row_cells.append(Paragraph(display_text, cell_style))
                    else:
                        row_cells.append(Paragraph("<font color='grey'>---</font>", cell_style))
            else:
                row_cells.append("")
                for _ in range(spb):
                    row_cells.append("")

            # Spacer
            row_cells.append("")

            # MIDDLE
            b_mid = L + i + 1
            if i < M:
                row_cells.append(f"B{b_mid}")
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_mid, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        display_text = f"<b>{a.usn}</b><br/>{subj_text}"
                        row_cells.append(Paragraph(display_text, cell_style))
                    else:
                        row_cells.append(Paragraph("<font color='grey'>---</font>", cell_style))
            else:
                row_cells.append("")
                for _ in range(spb):
                    row_cells.append("")

            # Spacer
            row_cells.append("")

            # RIGHT
            b_right = L + M + i + 1
            if i < R:
                row_cells.append(f"B{b_right}")
                for pos in range(1, spb + 1):
                    a = alloc_map.get((b_right, pos))
                    if a:
                        subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else (a.exam.subject if a.exam else '')
                        display_text = f"<b>{a.usn}</b><br/>{subj_text}"
                        row_cells.append(Paragraph(display_text, cell_style))
                    else:
                        row_cells.append(Paragraph("<font color='grey'>---</font>", cell_style))
            else:
                row_cells.append("")
                for _ in range(spb):
                    row_cells.append("")

            table_data.append(row_cells)

        # Table Styles
        t_style = [
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BACKGROUND', (0, 0), (spb, 0), colors.HexColor('#e6f7ff')),
            ('BACKGROUND', (spb + 2, 0), (2 * spb + 2, 0), colors.HexColor('#f6ffed')),
            ('BACKGROUND', (2 * spb + 4, 0), (3 * spb + 4, 0), colors.HexColor('#fff7e6')),
            ('SPAN', (0, 0), (spb, 0)),
            ('SPAN', (spb + 2, 0), (2 * spb + 2, 0)),
            ('SPAN', (2 * spb + 4, 0), (3 * spb + 4, 0)),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]

        for r in range(1, max_benches + 1):
            # LEFT column seats
            if r - 1 < L:
                t_style.append(('FONTNAME', (0, r), (0, r), 'Helvetica-Bold'))
                t_style.append(('BACKGROUND', (0, r), (0, r), colors.HexColor('#fafafa')))
                for col in range(1, spb + 1):
                    t_style.append(('BOX', (col, r), (col, r), 0.5, colors.grey))
                    t_style.append(('BACKGROUND', (col, r), (col, r), colors.white))
            # MIDDLE column seats
            if r - 1 < M:
                t_style.append(('FONTNAME', (spb + 2, r), (spb + 2, r), 'Helvetica-Bold'))
                t_style.append(('BACKGROUND', (spb + 2, r), (spb + 2, r), colors.HexColor('#fafafa')))
                for col in range(spb + 3, 2 * spb + 3):
                    t_style.append(('BOX', (col, r), (col, r), 0.5, colors.grey))
                    t_style.append(('BACKGROUND', (col, r), (col, r), colors.white))
            # RIGHT column seats
            if r - 1 < R:
                t_style.append(('FONTNAME', (2 * spb + 4, r), (2 * spb + 4, r), 'Helvetica-Bold'))
                t_style.append(('BACKGROUND', (2 * spb + 4, r), (2 * spb + 4, r), colors.HexColor('#fafafa')))
                for col in range(2 * spb + 5, 3 * spb + 5):
                    t_style.append(('BOX', (col, r), (col, r), 0.5, colors.grey))
                    t_style.append(('BACKGROUND', (col, r), (col, r), colors.white))

        # Column widths
        col_widths = []
        for c_idx in range(3 * spb + 5):
            if c_idx in [0, spb + 2, 2 * spb + 4]: # Label
                col_widths.append(30)
            elif c_idx in [spb + 1, 2 * spb + 3]: # Spacer
                col_widths.append(25)
            else: # Seat box
                col_widths.append(65)

        grid_table = Table(table_data, colWidths=col_widths)
        grid_table.setStyle(TableStyle(t_style))
        story.append(grid_table)
        story.append(PageBreak())

def add_pdf_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    today = datetime.now().strftime('%Y-%m-%d')
    canvas.drawCentredString(doc.pagesize[0] / 2.0, 15, f"Generated on: {today}")
    canvas.restoreState()

@reports_bp.route('/api/reports/session/pdf', methods=['GET'])
def download_session_pdf():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == date_val, Exam.session == session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found for this session."}), 404

        output = io.BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=landscape(A4),
            leftMargin=20,
            rightMargin=20,
            topMargin=20,
            bottomMargin=25
        )

        from reportlab.lib.styles import ParagraphStyle
        styles = getSampleStyleSheet()
        story = []

        append_session_pdf_story(date_str, session, allocations, story, styles)

        doc.build(story, onFirstPage=add_pdf_footer, onLaterPages=add_pdf_footer)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@reports_bp.route('/api/reports/all_sessions/excel', methods=['GET'])
def download_all_sessions_excel():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found in the system."}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == target_date, Exam.session == target_session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found in the system."}), 404

        output = generate_excel_workbook("All Days", "Global", allocations, global_mode=True)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"global_seating_arrangement.xlsx"
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
def download_all_sessions_pdf():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found in the system."}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == target_date, Exam.session == target_session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found in the system."}), 404

        output = io.BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=landscape(A4),
            leftMargin=20,
            rightMargin=20,
            topMargin=20,
            bottomMargin=25
        )

        from reportlab.lib.styles import ParagraphStyle
        styles = getSampleStyleSheet()
        story = []

        append_session_pdf_story("All Days", "Global", allocations, story, styles, global_mode=True)

        doc.build(story, onFirstPage=add_pdf_footer, onLaterPages=add_pdf_footer)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"global_seating_arrangement.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

def get_global_session_keys():
    # Helper to find the largest group of sessions that share the exact same seating pattern
    session_allocs = db.session.query(Exam.date, Exam.session, SeatingAllocation.usn, SeatingAllocation.seat_id).join(Exam).all()
    
    from collections import defaultdict
    session_to_allocs = defaultdict(set)
    for d, s, usn, seat_id in session_allocs:
        session_to_allocs[(d, s or 'FN')].add((usn, seat_id))
        
    pattern_to_sessions = defaultdict(list)
    for sess, allocs in session_to_allocs.items():
        pattern_to_sessions[frozenset(allocs)].append(sess)
        
    if not pattern_to_sessions:
        return []
        
    # Find the pattern with the most sessions (tie-breaker: size of allocation)
    largest_pattern = max(pattern_to_sessions.keys(), key=lambda p: (len(pattern_to_sessions[p]), len(p)))
    
    # If the largest pattern only applies to 1 session, there is no global pattern
    if len(pattern_to_sessions[largest_pattern]) <= 1:
        return []
        
    return pattern_to_sessions[largest_pattern]

@reports_bp.route('/api/reports/sessions_status', methods=['GET'])
def get_sessions_status():
    try:
        # Get all distinct sessions from exams
        all_exams = db.session.query(Exam.date, Exam.session).distinct().all()
        
        # Get all allocated sessions
        allocated_exams = db.session.query(Exam.date, Exam.session).join(SeatingAllocation).distinct().all()
        allocated_set = set((d, s or 'FN') for d, s in allocated_exams)
        
        global_sessions_list = get_global_session_keys()
        global_sessions_set = set(global_sessions_list)

        data = {
            "global_sessions": [],
            "custom_sessions": [],
            "unallocated_sessions": []
        }
        
        for d, s in all_exams:
            s_val = s or 'FN'
            key = f"{d.strftime('%Y-%m-%d')}_{s_val}"
            session_obj = {
                "date": d.strftime('%Y-%m-%d'),
                "session": s_val,
                "key": key
            }
            if (d, s_val) in global_sessions_set:
                data["global_sessions"].append(session_obj)
            elif (d, s_val) in allocated_set:
                data["custom_sessions"].append(session_obj)
            else:
                data["unallocated_sessions"].append(session_obj)
                
        data["global_sessions"].sort(key=lambda x: (x['date'], x['session']))
        data["custom_sessions"].sort(key=lambda x: (x['date'], x['session']))
        data["unallocated_sessions"].sort(key=lambda x: (x['date'], x['session']))

        return jsonify({
            "success": True,
            "data": data
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@allocation_bp.route('/api/allocation/all_sessions', methods=['GET'])
def get_all_sessions():
    try:
        allocated_exams = db.session.query(Exam.date, Exam.session).join(SeatingAllocation).distinct().all()
        
        data = []
        for d, s in allocated_exams:
            data.append({
                'date': d.strftime('%Y-%m-%d'),
                'session': s or 'FN',
                'key': f"{d.strftime('%Y-%m-%d')}_{s or 'FN'}"
            })
            
        # Sort by date descending, then session
        data.sort(key=lambda x: (x['date'], x['session']))
        
        return jsonify({
            "success": True,
            "data": data
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@allocation_bp.route('/api/allocation/global_pattern', methods=['GET'])
def get_global_pattern():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found"}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == target_date, Exam.session == target_session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found"}), 404

        data = []
        for a in allocations:
            subj_text = f"{a.student.branch} - Sem {a.student.sem}" if a.student else 'Global'
            data.append({
                'allocation_id': a.allocation_id,
                'usn': a.usn,
                'student_name': a.student.name if a.student else '',
                'branch': a.student.branch if a.student else '',
                'sem': a.student.sem if a.student else '',
                'seat_id': a.seat_id,
                'bench_number': a.seat.bench_number if a.seat else '',
                'seat_position': a.seat.seat_position if a.seat else '',
                'room_id': a.seat.room_id if a.seat else '',
                'room_number': a.seat.classroom.room_number if (a.seat and a.seat.classroom) else '',
                'exam_id': a.exam_id,
                'subject': subj_text
            })

        room_ids = list(set(a.seat.room_id for a in allocations if a.seat))
        seats_data = []
        if room_ids:
            all_seats = Seat.query.filter(Seat.room_id.in_(room_ids)).all()
            seats_data = [{
                'seat_id': s.seat_id,
                'room_id': s.room_id,
                'bench_number': s.bench_number,
                'seat_position': s.seat_position
            } for s in all_seats]

        return jsonify({
            "success": True,
            "data": data,
            "seats": seats_data,
            "total": len(data)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@allocation_bp.route('/api/allocation/generate_all', methods=['POST'])
def generate_all_allocations():
    try:
        data = request.get_json()
        mix_sems = data.get('mix_sems', True)
        
        # 1. Fetch all students
        students = Student.query.all()
        if not students:
            return jsonify({"success": False, "error": "No students found in the database."}), 400
            
        # 2. Fetch all classrooms and blocks
        classrooms = Classroom.query.order_by(Classroom.room_number).all()
        available_blocks = []

        for room in classrooms:
            seats = Seat.query.filter_by(room_id=room.room_id).all()
            seat_map = {(s.bench_number, s.seat_position): s for s in seats}

            L = room.left_benches or 0
            M = room.middle_benches or 0
            R = room.right_benches or 0
            spb = room.seats_per_bench or 2
            
            # Left block
            left_block = []
            for b in range(1, L + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: left_block.append(bench_seats)
            if left_block: available_blocks.append(left_block)

            # Middle block
            mid_block = []
            for b in range(L + 1, L + M + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: mid_block.append(bench_seats)
            if mid_block: available_blocks.append(mid_block)

            # Right block
            right_block = []
            for b in range(L + M + 1, L + M + R + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat: bench_seats.append(seat)
                if bench_seats: right_block.append(bench_seats)
            if right_block: available_blocks.append(right_block)
            
        total_available = sum(len(bench) for block in available_blocks for bench in block)
        if len(students) > total_available:
            return jsonify({
                "success": False,
                "error": f"Not enough seats! Students: {len(students)}, Available: {total_available}"
            }), 400

        # Group students
        students_by_group = defaultdict(list)
        for s in students:
            group_key = (s.sem, s.branch)
            students_by_group[group_key].append(s)
            
        for group_key in students_by_group:
            students_by_group[group_key].sort(key=lambda s: s.usn)
            
        block_idx = 0
        student_to_seat = {} # usn -> seat_id
        
        while block_idx < len(available_blocks) and sum(len(lst) for lst in students_by_group.values()) > 0:
            block = available_blocks[block_idx]
            block_idx += 1
            if not block: continue
            
            max_spb = max(len(bench) for bench in block)
            active_branches = [None] * max_spb
            
            def get_next_largest_group(col_idx):
                if max_spb == 3 and col_idx == 2:
                    if active_branches[0] is not None and len(students_by_group[active_branches[0]]) > 0:
                        return active_branches[0]
                        
                best_group = None
                max_len = 0
                active_sems = set(g[0] for g in active_branches if g is not None)
                
                for g, st_list in students_by_group.items():
                    if g not in active_branches and g[0] not in active_sems and len(st_list) > max_len:
                        max_len = len(st_list)
                        best_group = g
                        
                if best_group is None:
                    for g, st_list in students_by_group.items():
                        if g not in active_branches and len(st_list) > max_len:
                            max_len = len(st_list)
                            best_group = g
                            
                return best_group

            for p in range(max_spb):
                active_branches[p] = get_next_largest_group(p)

            for bench in block:
                for p in range(len(bench)):
                    seat = bench[p]
                    
                    if active_branches[p] is not None and len(students_by_group[active_branches[p]]) == 0:
                        active_branches[p] = get_next_largest_group(p)
                        
                    group_to_use = active_branches[p]
                    
                    if group_to_use is None or len(students_by_group[group_to_use]) == 0:
                        fallback_group = None
                        max_l = 0
                        for g, st_list in students_by_group.items():
                            if len(st_list) > max_l:
                                max_l = len(st_list)
                                fallback_group = g
                        if fallback_group:
                            active_branches[p] = fallback_group
                            group_to_use = fallback_group

                    if group_to_use is not None and len(students_by_group[group_to_use]) > 0:
                        student = students_by_group[group_to_use].pop(0)
                        student_to_seat[student.usn] = seat.seat_id
                        
        # 3. Clear all allocations
        SeatingAllocation.query.delete()
        db.session.commit()
        
        # 4. Map students to their exams
        allocations_to_save = []
        exams = Exam.query.all()
        for exam in exams:
            # find students for this exam
            st_list = Student.query.filter_by(sem=exam.sem, branch=exam.branch).all()
            for s in st_list:
                if s.usn in student_to_seat:
                    allocations_to_save.append(SeatingAllocation(
                        usn=s.usn,
                        seat_id=student_to_seat[s.usn],
                        exam_id=exam.id
                    ))
                    
        db.session.bulk_save_objects(allocations_to_save)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": f"Global seating generated successfully! {len(allocations_to_save)} allocations made.",
            "allocated": len(allocations_to_save)
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
@allocation_bp.route('/api/allocation/detect_mode', methods=['GET'])
def detect_allocation_mode():
    """Auto-detect whether allocations are 'all' (global/same for all days) or 'single' (per session)."""
    try:
        from sqlalchemy import func
        
        # Check if there are any allocations at all
        total_allocs = SeatingAllocation.query.count()
        if total_allocs == 0:
            return jsonify({"success": True, "mode": "single", "reason": "no_allocations"})
        
        # Check if any student has the same seat_id across multiple different exams
        # For global mode: same USN + same seat_id appears with different exam_ids
        duplicates = db.session.query(
            SeatingAllocation.usn,
            SeatingAllocation.seat_id,
            func.count(func.distinct(SeatingAllocation.exam_id)).label('exam_count')
        ).group_by(
            SeatingAllocation.usn,
            SeatingAllocation.seat_id
        ).having(
            func.count(func.distinct(SeatingAllocation.exam_id)) > 1
        ).first()
        
        if duplicates:
            return jsonify({"success": True, "mode": "all", "reason": "global_pattern_detected"})
        else:
            return jsonify({"success": True, "mode": "single", "reason": "per_session"})
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "mode": "single"}), 500


@students_bp.route('/api/student/seating/<usn>', methods=['GET'])
def get_student_seating(usn):
    try:
        allocations = SeatingAllocation.query.filter(db.func.lower(SeatingAllocation.usn) == usn.lower()).all()
        
        if not allocations:
            return jsonify({"message": "No seating allocation found for this USN"}), 404
            
        results = []
        for alloc in allocations:
            if not alloc.seat or not alloc.exam or not alloc.student:
                continue
                
            seat = alloc.seat
            exam = alloc.exam
            classroom = seat.classroom
            student = alloc.student
            
            # Determine column
            bench = seat.bench_number
            L = classroom.left_benches or 0
            M = classroom.middle_benches or 0
            
            if bench <= L:
                bench_column = "Left"
                relative_bench = bench
            elif bench <= L + M:
                bench_column = "Middle"
                relative_bench = bench - L
            else:
                bench_column = "Right"
                relative_bench = bench - (L + M)
                
            # Determine seat position subtitle
            spb = classroom.seats_per_bench or 2
            pos = seat.seat_position
            
            if spb == 2:
                pos_label = "Left" if pos == 1 else "Right"
            else:
                if pos == 1:
                    pos_label = "Left"
                elif pos == 2:
                    pos_label = "Middle"
                else:
                    pos_label = "Right"
                    
            # Create label: Seat position initial + relative bench number
            seat_label = pos_label[0].upper() + str(relative_bench)
            
            # Format session
            session_str = "Morning" if exam.session == 'FN' else "Afternoon" if exam.session == 'AN' else exam.session
            
            # Format date
            date_str = exam.date.strftime('%d-%m-%Y') if exam.date else ''
            
            results.append({
                "student_name": student.name,
                "usn": student.usn,
                "subject_name": exam.subject,
                "exam_date": date_str,
                "session": session_str,
                "room_number": classroom.room_number,
                "bench_column": bench_column,
                "seat_label": seat_label,
                "pos_label": pos_label
            })
            
        if not results:
            return jsonify({"message": "No seating allocation found for this USN"}), 404
            
        return jsonify(results), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
