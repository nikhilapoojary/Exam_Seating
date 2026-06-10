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
from reportlab.lib.styles import getSampleStyleSheet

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
        db.session.delete(classroom)
        db.session.commit()
        return jsonify({"success": True, "message": f"Classroom {room_id} deleted"})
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
            session    = data.get('session', 'MN'),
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
            
            # Process MN session
            fn_subjects = parse_subjects_cell(fn_cell)
            for item in fn_subjects:
                for branch in item['branches']:
                    exam = Exam(
                        subject=item['subject'],
                        date=date_val,
                        sem=sem_val,
                        branch=branch,
                        session='MN'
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

        # Delete any existing seating allocations for this session's exams
        exam_ids = [e.id for e in exams]
        SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).delete(synchronize_session=False)
        db.session.commit()

        # Fetch available benches across all classrooms in row-wise order
        classrooms = Classroom.query.order_by(Classroom.room_number).all()
        available_benches = [] # list of lists of Seat objects (each list is one bench)

        for room in classrooms:
            seats = Seat.query.filter_by(room_id=room.room_id).all()
            seat_map = {(s.bench_number, s.seat_position): s for s in seats}

            L = room.left_benches or 0
            M = room.middle_benches or 0
            R = room.right_benches or 0
            spb = room.seats_per_bench or 2
            max_benches = max(L, M, R)

            # Column-wise traversal: Left column first, then Middle column, then Right column
            # Left column
            for b in range(1, L + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat:
                        bench_seats.append(seat)
                if bench_seats:
                    available_benches.append(bench_seats)

            # Middle column
            for b in range(L + 1, L + M + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat:
                        bench_seats.append(seat)
                if bench_seats:
                    available_benches.append(bench_seats)

            # Right column
            for b in range(L + M + 1, L + M + R + 1):
                bench_seats = []
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat:
                        bench_seats.append(seat)
                if bench_seats:
                    available_benches.append(bench_seats)

        # Check total capacity
        total_available = sum(len(b) for b in available_benches)
        if total_needed > total_available:
            return jsonify({
                "success": False,
                "error": f"Not enough seats! Students: {total_needed}, Available: {total_available}"
            }), 400

        allocations_to_save = []
        bench_idx = 0
        seat_idx = 0

        # We keep track of how many same-subject adjacencies we have on benches
        bench_subjects = defaultdict(list)

        if mix_sems:
            # Group students by subject/exam
            groups = []
            for exam in exams:
                st_list = exam_to_students[exam.id]
                if st_list:
                    # Sort students by USN to keep them in order
                    st_sorted = sorted(st_list, key=lambda s: s.usn)
                    groups.append((exam.id, exam.subject, st_sorted))
            
            # Sort groups by student count descending
            groups.sort(key=lambda g: len(g[2]), reverse=True)

            # Group benches by seat position
            max_pos = 0
            for bench in available_benches:
                for seat in bench:
                    if seat.seat_position > max_pos:
                        max_pos = seat.seat_position

            seat_positions = defaultdict(list)
            for p in range(1, max_pos + 1):
                for bench in available_benches:
                    for seat in bench:
                        if seat.seat_position == p:
                            seat_positions[p].append(seat)

            # Perform allocation
            allocations_map = {} # seat_id -> (student, exam_id, subject)

            # First, allocate each group to its primary seat position
            for i in range(len(groups)):
                exam_id, subject, st_list = groups[i]
                primary_pos = (i % max_pos) + 1
                seats = seat_positions[primary_pos]
                for seat in seats:
                    if not st_list:
                        break
                    if seat.seat_id not in allocations_map:
                        student = st_list.pop(0)
                        allocations_map[seat.seat_id] = (student, exam_id, subject)

            # Overflow allocation: place remaining students into any remaining empty seats
            for i in range(len(groups)):
                exam_id, subject, st_list = groups[i]
                if not st_list:
                    continue
                for p in range(1, max_pos + 1):
                    for seat in seat_positions[p]:
                        if not st_list:
                            break
                        if seat.seat_id not in allocations_map:
                            student = st_list.pop(0)
                            allocations_map[seat.seat_id] = (student, exam_id, subject)

            # Convert allocations_map to database objects
            for seat_id, (student, exam_id, subject) in allocations_map.items():
                allocations_to_save.append(SeatingAllocation(
                    usn=student.usn,
                    seat_id=seat_id,
                    exam_id=exam_id
                ))
                # For conflict calculations
                seat_obj = next(s for b in available_benches for s in b if s.seat_id == seat_id)
                bench_subjects[(seat_obj.room_id, seat_obj.bench_number)].append(subject)
        else:
            # Group exams by semester
            sem_to_exams = defaultdict(list)
            for exam in exams:
                sem_to_exams[exam.sem].append(exam)

            sorted_sems = sorted(sem_to_exams.keys())
            bench_idx = 0

            for sem in sorted_sems:
                # Group semester's students by branch/subject
                sem_groups = []
                sem_students_count = 0
                for exam in sem_to_exams[sem]:
                    st_list = exam_to_students[exam.id]
                    if st_list:
                        st_sorted = sorted(st_list, key=lambda s: s.usn)
                        sem_groups.append((exam.id, exam.subject, st_sorted))
                        sem_students_count += len(st_sorted)

                if sem_students_count == 0:
                    continue

                # Sort sem_groups by student count descending
                sem_groups.sort(key=lambda g: len(g[2]), reverse=True)

                # Group benches assigned to this semester
                sem_benches = []
                seats_count = 0
                while bench_idx < len(available_benches) and seats_count < sem_students_count:
                    bench = available_benches[bench_idx]
                    sem_benches.append(bench)
                    seats_count += len(bench)
                    bench_idx += 1

                # Group benches by seat position
                max_pos = 0
                for bench in sem_benches:
                    for seat in bench:
                        if seat.seat_position > max_pos:
                            max_pos = seat.seat_position

                seat_positions = defaultdict(list)
                for p in range(1, max_pos + 1):
                    for bench in sem_benches:
                        for seat in bench:
                            if seat.seat_position == p:
                                seat_positions[p].append(seat)

                # Perform allocation for this semester
                allocations_map = {}

                # First, allocate each group to its primary seat position
                for i in range(len(sem_groups)):
                    exam_id, subject, st_list = sem_groups[i]
                    primary_pos = (i % max_pos) + 1
                    seats = seat_positions[primary_pos]
                    for seat in seats:
                        if not st_list:
                            break
                        if seat.seat_id not in allocations_map:
                            student = st_list.pop(0)
                            allocations_map[seat.seat_id] = (student, exam_id, subject)

                # Overflow allocation
                for i in range(len(sem_groups)):
                    exam_id, subject, st_list = sem_groups[i]
                    if not st_list:
                        continue
                    for p in range(1, max_pos + 1):
                        for seat in seat_positions[p]:
                            if not st_list:
                                break
                            if seat.seat_id not in allocations_map:
                                student = st_list.pop(0)
                                allocations_map[seat.seat_id] = (student, exam_id, subject)

                # Convert to database objects
                for seat_id, (student, exam_id, subject) in allocations_map.items():
                    allocations_to_save.append(SeatingAllocation(
                        usn=student.usn,
                        seat_id=seat_id,
                        exam_id=exam_id
                    ))
                    # For conflict calculations
                    seat_obj = next(s for b in sem_benches for s in b if s.seat_id == seat_id)
                    bench_subjects[(seat_obj.room_id, seat_obj.bench_number)].append(subject)

        # Save allocations
        db.session.bulk_save_objects(allocations_to_save)
        db.session.commit()

        # Count conflicts
        conflicts = 0
        for bench, subs in bench_subjects.items():
            if len(subs) > 1 and len(set(subs)) < len(subs):
                conflicts += 1

        return jsonify({
            "success": True,
            "message": f"Seating arrangement generated for {len(allocations_to_save)} students. Benches with adjacent same-subject seats: {conflicts}",
            "allocated": len(allocations_to_save),
            "conflicts": conflicts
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

        if target_alloc:
            # Swap seats
            alloc.seat_id = target_seat_id
            target_alloc.seat_id = old_seat_id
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
                            text_val = f"{a.usn}\n{a.exam.subject}"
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
                            text_val = f"{a.usn}\n{a.exam.subject}"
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
                            text_val = f"{a.usn}\n{a.exam.subject}"
                            worksheet.write(row_idx, 2 * spb + 4 + pos, text_val, get_seat_format(a.student.branch if a.student else None))
                        else:
                            worksheet.write(row_idx, 2 * spb + 4 + pos, "---", empty_fmt)
                else:
                    worksheet.write(row_idx, 2 * spb + 4, "", empty_fmt)
                    for pos in range(1, spb + 1):
                        worksheet.write(row_idx, 2 * spb + 4 + pos, "", empty_fmt)

        workbook.close()
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.xlsx"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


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

        # Group allocations by room_id
        room_allocations = defaultdict(list)
        for a in allocations:
            if a.seat:
                room_allocations[a.seat.room_id].append(a)

        room_ids = list(room_allocations.keys())
        classrooms = Classroom.query.filter(Classroom.room_id.in_(room_ids)).order_by(Classroom.room_number).all()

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

        story = []

        for idx, classroom in enumerate(classrooms):
            # Header
            story.append(Paragraph(f"<b>Room Number: {classroom.room_number}</b>", title_style))
            story.append(Spacer(1, 4))
            story.append(Paragraph(f"Session: {date_str} ({session})", sub_style))
            story.append(Spacer(1, 4))
            
            # Show subjects in this room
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
                            display_text = f"<b>{a.usn}</b><br/>{a.exam.subject}"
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
                            display_text = f"<b>{a.usn}</b><br/>{a.exam.subject}"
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
                            display_text = f"<b>{a.usn}</b><br/>{a.exam.subject}"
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

            # Page break for next classroom
            if idx < len(classrooms) - 1:
                story.append(PageBreak())

        # Footer
        def add_footer(canvas, doc):
            canvas.saveState()
            canvas.setFont('Helvetica', 8)
            today = datetime.now().strftime('%Y-%m-%d')
            canvas.drawCentredString(doc.pagesize[0] / 2.0, 15, f"Generated on: {today}")
            canvas.restoreState()

        doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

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
            session_str = "Morning" if exam.session == 'MN' else "Afternoon" if exam.session == 'AN' else exam.session
            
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
