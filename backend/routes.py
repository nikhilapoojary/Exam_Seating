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


# =====================================================================
# ALLOCATION ROUTES
# =====================================================================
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

        # Fetch all students for exam sem (all branches together)
        students_raw = Student.query.filter_by(sem=exam.sem).all()

        if not students_raw:
            return jsonify({
                "success": False,
                "error":   f"No students found for sem={exam.sem}"
            }), 404

        # Group students by branch
        branch_groups = defaultdict(list)
        for s in students_raw:
            branch_groups[s.branch].append(s)

        # Sort each branch group by USN ascending
        for branch in branch_groups:
            branch_groups[branch].sort(key=lambda s: s.usn)

        # Interleave branches per bench seat by seat (round-robin style)
        sorted_branches = sorted(branch_groups.keys())
        interleaved_students = []
        branch_lists = {b: list(branch_groups[b]) for b in sorted_branches}

        while any(branch_lists.values()):
            for branch in sorted_branches:
                if branch_lists[branch]:
                    interleaved_students.append(branch_lists[branch].pop(0))

        # Get seats already used on same date
        used_seat_ids = db.session.query(SeatingAllocation.seat_id)\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\
            .filter(Exam.date == exam.date)\
            .all()
        used_seat_ids = {s[0] for s in used_seat_ids}

        # Fetch available seats across all classrooms column-wise
        classrooms = Classroom.query.order_by(Classroom.room_number).all()
        available_seats = []

        for room in classrooms:
            seats = Seat.query.filter_by(room_id=room.room_id).all()
            seat_map = {(s.bench_number, s.seat_position): s for s in seats}

            L = room.left_benches or 0
            M = room.middle_benches or 0
            R = room.right_benches or 0
            spb = room.seats_per_bench or 2

            # Left column
            for b in range(1, L + 1):
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat and seat.seat_id not in used_seat_ids:
                        available_seats.append(seat)

            # Middle column
            for b in range(L + 1, L + M + 1):
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat and seat.seat_id not in used_seat_ids:
                        available_seats.append(seat)

            # Right column
            for b in range(L + M + 1, L + M + R + 1):
                for pos in range(1, spb + 1):
                    seat = seat_map.get((b, pos))
                    if seat and seat.seat_id not in used_seat_ids:
                        available_seats.append(seat)

        # Check if enough seats
        if len(interleaved_students) > len(available_seats):
            return jsonify({
                "success": False,
                "error": f"Not enough seats! Students: {len(interleaved_students)}, Available: {len(available_seats)}"
            }), 400

        # Save allocations
        allocations = []
        for i, student in enumerate(interleaved_students):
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
        # Manual serialization to ensure frontend gets everything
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
        return jsonify({
            "success": True,
            "data":    data,
            "total":   len(data)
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
            "message": f"Deleted {deleted} allocations"
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================================
# REPORTS ROUTES
# =====================================================================
@reports_bp.route('/api/reports/<int:exam_id>/excel', methods=['GET'])
def download_excel(exam_id):
    try:
        exam        = Exam.query.get(exam_id)
        allocations = SeatingAllocation.query.filter_by(exam_id=exam_id).all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocation found"}), 404

        output    = io.BytesIO()
        workbook  = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Seating Chart')

        title_fmt  = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        header_fmt = workbook.add_format({'bold': True, 'bg_color': '#003366', 'font_color': 'white', 'border': 1})
        cell_fmt   = workbook.add_format({'border': 1})
        alt_fmt    = workbook.add_format({'border': 1, 'bg_color': '#f0f4ff'})

        worksheet.merge_range(
            'A1:G1',
            f"Seating Chart — {exam.subject} | Date: {exam.date} | Sem: {exam.sem} | Branch: {exam.branch}",
            title_fmt
        )

        headers = ['#', 'USN', 'Student Name', 'Branch', 'Room', 'Bench No.', 'Seat Position']
        for col, h in enumerate(headers):
            worksheet.write(1, col, h, header_fmt)

        worksheet.set_column('A:A', 5)
        worksheet.set_column('B:B', 18)
        worksheet.set_column('C:C', 25)
        worksheet.set_column('D:D', 12)
        worksheet.set_column('E:E', 10)
        worksheet.set_column('F:F', 12)
        worksheet.set_column('G:G', 15)

        for i, a in enumerate(allocations):
            row = i + 2
            fmt = cell_fmt if i % 2 == 0 else alt_fmt
            worksheet.write(row, 0, i + 1, fmt)
            worksheet.write(row, 1, a.usn, fmt)
            worksheet.write(row, 2, a.student.name if a.student else '', fmt)
            worksheet.write(row, 3, a.student.branch if a.student else '', fmt)
            worksheet.write(row, 4, f"Room {a.seat.room_id}" if a.seat else '', fmt)
            worksheet.write(row, 5, a.seat.bench_number if a.seat else '', fmt)
            worksheet.write(row, 6, f"Seat {a.seat.seat_position}" if a.seat else '', fmt)

        workbook.close()
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"seating_{exam.subject}_{exam.date}.xlsx"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@reports_bp.route('/api/reports/<int:exam_id>/pdf', methods=['GET'])
def download_pdf(exam_id):
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({"success": False, "error": "Exam not found"}), 404

        allocations = SeatingAllocation.query.filter_by(exam_id=exam_id).all()
        if not allocations:
            return jsonify({"success": False, "error": "No allocation found"}), 404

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

        styles = getSampleStyleSheet()
        title_style = styles['Title']
        title_style.fontSize = 18
        title_style.leading = 22
        title_style.alignment = 1

        sub_style = styles['Normal']
        sub_style.fontSize = 10
        sub_style.leading = 13
        sub_style.alignment = 1

        story = []

        for idx, classroom in enumerate(classrooms):
            # Header
            story.append(Paragraph(f"Room Number: {classroom.room_number}", title_style))
            story.append(Spacer(1, 4))
            story.append(Paragraph(f"Exam: {exam.subject}  |  Date: {exam.date}  |  Sem: {exam.sem}", sub_style))
            story.append(Spacer(1, 4))
            story.append(Paragraph(f"Total students allocated: {len(room_allocations[classroom.room_id])}", sub_style))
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
                    alloc_map[(a.seat.bench_number, a.seat.seat_position)] = a.usn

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
                        row_cells.append(alloc_map.get((b_left, pos), "---"))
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
                        row_cells.append(alloc_map.get((b_mid, pos), "---"))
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
                        row_cells.append(alloc_map.get((b_right, pos), "---"))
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
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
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
            download_name=f"seating_{exam.subject}_{exam.date}.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
