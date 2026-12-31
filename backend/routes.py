from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
from flask import Blueprint, request, jsonify, send_file
from models import db, Student, Teacher, Classroom, Exam, Seat, SeatingAllocation
from auth_utils import admin_required
import pandas as pd
from datetime import datetime
from collections import defaultdict
import io
import xlsxwriter
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from file_validation import is_valid_excel_file
from extensions import limiter

# =====================================================================
# Blueprints
# =====================================================================
from allocation_logic import compute_allocations
students_bp = Blueprint('students', __name__)
classrooms_bp = Blueprint('classrooms', __name__)
exams_bp = Blueprint('exams', __name__)
allocation_bp = Blueprint('allocation', __name__)
reports_bp = Blueprint('reports', __name__)


# =====================================================================
# STUDENTS ROUTES
# =====================================================================
@students_bp.route('/api/students', methods=['GET'])
@admin_required
def get_students():
    try:
        students = Student.query.all()
        return jsonify({
            "success": True,
            "data":    [s.to_dict() for s in students],
            "total":   len(students)
        })
    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@students_bp.route('/api/students/template', methods=['GET'])
def download_student_template():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side
        import io

        wb = Workbook()
        ws = wb.active
        ws.title = "Students"

        # Headers exactly matching screenshot
        ws['A1'] = "USN"
        ws['B1'] = "Student Name"

        header_side = Side(style='thin', color='000000')
        header_border = Border(left=header_side, right=header_side, top=header_side, bottom=header_side)
        header_font = Font(name='Calibri', size=11, bold=True)

        ws.row_dimensions[1].height = 24
        ws['A1'].font = header_font
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
        ws['A1'].border = header_border

        ws['B1'].font = header_font
        ws['B1'].alignment = Alignment(horizontal='center', vertical='center')
        ws['B1'].border = header_border

        ws.column_dimensions['A'].width = 18
        ws.column_dimensions['B'].width = 30

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='student_template.xlsx'
        )
    except Exception as e:
        import logging
        logging.error(f"Error generating template: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to generate Excel template"}), 500


@students_bp.route('/api/students/upload', methods=['POST'])
@limiter.limit('5 per minute')
@admin_required
def upload_students():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
            
        file = request.files['file']
        
        is_valid, error_msg = is_valid_excel_file(file)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400

        branch = request.form.get('branch')
        sem = request.form.get('sem')

        if not branch or not sem:
            return jsonify({"success": False, "error": "Branch and semester are required"}), 400
            
        try:
            sem = int(sem)
        except ValueError:
            return jsonify({"success": False, "error": "Semester must be a number"}), 400

        try:
            file_content = file.read()
            import io
            df = pd.read_excel(io.BytesIO(file_content))
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to read Excel file: {str(e)}"}), 400
            
        if len(df.columns) < 2:
            return jsonify({"success": False, "error": "Excel file must contain at least two columns for USN and Name"}), 400

        cols = df.columns.astype(str).str.lower().str.strip().tolist()
        df.columns = cols
        
        usn_col = None
        name_col = None
        
        for c in cols:
            if not usn_col and any(k in c for k in ['usn', 'reg', 'roll', 'id']):
                usn_col = c
            elif not name_col and any(k in c for k in ['name', 'student']):
                name_col = c
                
        if not usn_col or not name_col:
            return jsonify({"success": False, "error": "Missing column: Could not detect 'usn' and 'name' columns in the uploaded file."}), 400

        df.rename(columns={usn_col: 'usn', name_col: 'name'}, inplace=True)

        inserted_count = 0
        skipped_count = 0
        
        # MySQL unique constraints are case-insensitive by default.
        existing_usns = {s.usn.upper() for s in Student.query.all()}

        for _, row in df.iterrows():
            if pd.isna(row['usn']) or pd.isna(row['name']):
                continue
                
            usn = str(row['usn']).strip()
            name = str(row['name']).strip()
            
            if not usn or str(usn).lower() == 'nan':
                continue
                
            if usn.upper() in existing_usns:
                skipped_count += 1
                continue
                
            new_student = Student(
                usn=usn,
                name=name,
                sem=sem,
                branch=branch
            )
            db.session.add(new_student)
            existing_usns.add(usn.upper())
            inserted_count += 1

        db.session.commit()
        
        return jsonify({
            "success": True,
            "inserted": inserted_count,
            "skipped": skipped_count
        })

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error in upload_students: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": f"An internal server error occurred: {str(e)}"}), 500



@students_bp.route('/api/students/<usn>', methods=['DELETE'])
@admin_required
def delete_student(usn):
    try:
        student = Student.query.get(usn)
        if not student:
            return jsonify({"success": False, "error": "Student not found"}), 404
        db.session.delete(student)
        db.session.commit()
        return jsonify({"success": True, "message": f"Student {usn} deleted"})
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@students_bp.route('/api/students/group', methods=['DELETE'])
@admin_required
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
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


# =====================================================================
# CLASSROOMS ROUTES
# =====================================================================
@classrooms_bp.route('/api/classrooms', methods=['GET'])
@admin_required
def get_classrooms():
    try:
        classrooms = Classroom.query.all()
        return jsonify({
            "success": True,
            "data":    [c.to_dict() for c in classrooms]
        })
    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@classrooms_bp.route('/api/classrooms/template', methods=['GET'])
def download_classroom_template():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side
        import io

        wb = Workbook()
        ws = wb.active
        ws.title = "Classrooms"

        headers = ["Room no", "Benches in row 1", "Benches in row 2", "Benches in row 3", "No of students per bench"]
        ws.append(headers)

        header_side = Side(style='thin', color='000000')
        header_border = Border(left=header_side, right=header_side, top=header_side, bottom=header_side)
        header_font = Font(name='Calibri', size=11, bold=True)

        ws.row_dimensions[1].height = 24
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = header_border

        ws.column_dimensions['A'].width = 16
        ws.column_dimensions['B'].width = 20
        ws.column_dimensions['C'].width = 20
        ws.column_dimensions['D'].width = 20
        ws.column_dimensions['E'].width = 26

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='classroom_template.xlsx'
        )
    except Exception as e:
        import logging
        logging.error(f"Error generating classroom template: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to generate classroom template"}), 500


@classrooms_bp.route('/api/classrooms/upload', methods=['POST'])
@limiter.limit('5 per minute')
@admin_required
def upload_classrooms():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No file selected"}), 400

        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files are allowed"}), 400

        file_content = file.read()
        import io
        df = pd.read_excel(io.BytesIO(file_content))
        
        if len(df.columns) < 5:
            return jsonify({
                "success": False,
                "error": "Excel file must contain at least 5 columns (Room Number, Left Benches, Middle Benches, Right Benches, Seats per Bench)"
            }), 400

        # Rename first 5 columns based on their position, allowing any column headers
        cols = list(df.columns)
        df.rename(columns={
            cols[0]: 'room_number',
            cols[1]: 'left_benches',
            cols[2]: 'middle_benches',
            cols[3]: 'right_benches',
            cols[4]: 'seats_per_bench'
        }, inplace=True)

        added_count = 0
        skipped_rooms = []
        existing_room_numbers = {c.room_number for c in Classroom.query.all()}

        new_classrooms = []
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
            new_classrooms.append(classroom)
            existing_room_numbers.add(room_number)
            added_count += 1

        db.session.add_all(new_classrooms)
        db.session.flush()

        seat_mappings = []
        for classroom in new_classrooms:
            total_benches = (classroom.left_benches or 0) + (classroom.middle_benches or 0) + (classroom.right_benches or 0)
            for bench_num in range(1, total_benches + 1):
                for position in range(1, classroom.seats_per_bench + 1):
                    seat_mappings.append({
                        "room_id": classroom.room_id,
                        "bench_number": bench_num,
                        "seat_position": position
                    })
        
        if seat_mappings:
            from sqlalchemy import insert
            db.session.execute(insert(Seat), seat_mappings)

        db.session.commit()

        message = f"{added_count} classroom(s) added successfully!"
        if skipped_rooms:
            message += f" Skipped {len(skipped_rooms)} room(s) (duplicate or invalid data): {', '.join(skipped_rooms)}"

        return jsonify({"success": True, "message": message, "added": added_count})

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500
        
@classrooms_bp.route('/api/classrooms', methods=['POST'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@classrooms_bp.route('/api/classrooms/all', methods=['DELETE'])
@admin_required
def delete_all_classrooms():
    try:
        from models import SeatingAllocation, InvigilationDuty
        SeatingAllocation.query.delete(synchronize_session=False)
        InvigilationDuty.query.delete(synchronize_session=False)
        Seat.query.delete(synchronize_session=False)
        count = Classroom.query.delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"success": True, "message": f"Successfully deleted all {count} classroom(s)."}), 200
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@classrooms_bp.route('/api/classrooms/<int:room_id>', methods=['DELETE'])
@admin_required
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
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@classrooms_bp.route('/api/classrooms/<int:room_id>', methods=['PUT'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


# =====================================================================
# EXAMS ROUTES
# =====================================================================
@exams_bp.route('/api/exams', methods=['GET'])
@admin_required
def get_exams():
    try:
        exams = Exam.query.order_by(Exam.date).all()
        return jsonify({
            "success": True,
            "data":    [e.to_dict() for e in exams]
        })
    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@exams_bp.route('/api/exams', methods=['POST'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@exams_bp.route('/api/exams/<int:exam_id>', methods=['PUT'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500



def parse_subjects_cell(cell_value):
    results = []
    if not cell_value or str(cell_value).strip() == '' or str(cell_value) == 'nan':
        return results
    
    import re
    val = str(cell_value)
    
    # If there are parentheses, extract all "Subject (Branches)" pairs
    if '(' in val and ')' in val:
        matches = re.findall(r'([^()]+)\(([^()]+)\)', val)
        for subj, branches_str in matches:
            subj = subj.strip(' \n\t,/')
            if not subj: 
                continue
            
            # Split branches by comma or slash
            branches_str = branches_str.replace('/', ',')
            branches = [b.strip() for b in branches_str.split(',') if b.strip()]
            
            results.append({
                'subject': subj,
                'branches': branches
            })
    else:
        # If no parentheses at all, split by newline or comma
        parts = re.split(r'[\n,]+', val)
        for part in parts:
            if part.strip():
                results.append({
                    'subject': part.strip(),
                    'branches': ['ALL']
                })
                
    return results


@exams_bp.route('/api/exams/template', methods=['GET'])
def download_exam_template():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side
        import io

        wb = Workbook()
        ws = wb.active
        ws.title = "Timetable"

        headers = ["Date & Day", "9:30 am-11:00 am", "2.30 pm-4:00 pm"]
        ws.append(headers)

        header_side = Side(style='thin', color='000000')
        header_border = Border(left=header_side, right=header_side, top=header_side, bottom=header_side)
        header_font = Font(name='Calibri', size=11, bold=True)

        ws.row_dimensions[1].height = 24
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = header_border

        ws.column_dimensions['A'].width = 22
        ws.column_dimensions['B'].width = 35
        ws.column_dimensions['C'].width = 35

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='exam_timetable_template.xlsx'
        )
    except Exception as e:
        import logging
        logging.error(f"Error generating exam template: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to generate exam template"}), 500


@exams_bp.route('/api/exams/upload', methods=['POST'])
@limiter.limit('5 per minute')
@admin_required
def upload_timetable():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files['file']
        if not file.filename.endswith('.xlsx'):
            return jsonify({"success": False, "error": "Only .xlsx files allowed"}), 400

        # Read Excel with pandas, no header assumption
        file_content = file.read()
        import io
        df = pd.read_excel(io.BytesIO(file_content), header=None)
        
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@exams_bp.route('/api/exams/<int:exam_id>', methods=['DELETE'])
@admin_required
def delete_exam(exam_id):
    try:
        exam = Exam.query.get(exam_id)
        if not exam:
            return jsonify({"success": False, "error": "Exam not found"}), 404
        db.session.delete(exam)
        db.session.commit()
        return jsonify({"success": True, "message": f"Exam {exam_id} deleted"})
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@exams_bp.route('/api/exams/sem/<int:sem>', methods=['DELETE'])
@admin_required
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
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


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
@admin_required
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
        from allocation_logic import compute_allocations
        
        students_by_group = defaultdict(list)
        student_details = {} # usn -> (exam_id, subject)
        group_to_subject = {}
        
        for exam in exams:
            st_list = exam_to_students[exam.id]
            for s in st_list:
                group_key = (s.sem, s.branch)
                students_by_group[group_key].append(s)
                student_details[s.usn] = (exam.id, exam.subject)
                group_to_subject[group_key] = exam.subject
        
        success, message, allocations_to_save, _, extra_seats = compute_allocations(
            students_by_group, student_details, group_to_subject, session, mix_sems
        )
        
        if not success:
            return jsonify({
                "success": False,
                "error": message,
                "extra_seats": extra_seats
            }), 400
            
        # Delete any existing seating allocations for this session's exams
        exam_ids = [e.id for e in exams]
        SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).delete(synchronize_session=False)
        
        db.session.bulk_save_objects(allocations_to_save)
        db.session.commit()
        
        total_allocated = len(allocations_to_save)
        
        # Check for rooms with less than 15 students
        room_counts = defaultdict(int)
        seat_ids = [a.seat_id for a in allocations_to_save]
        if seat_ids:
            seats_assigned = Seat.query.filter(Seat.seat_id.in_(seat_ids)).all()
            for s in seats_assigned:
                room_counts[s.room_id] += 1
                
        low_count_rooms = [r for r, count in room_counts.items() if count < 15]
        warning_msg = None
        
        total_needed = sum(len(st_list) for st_list in exam_to_students.values())
        if total_allocated < total_needed:
            warning_msg = f"Only {total_allocated} out of {total_needed} students could be allocated. You need more rooms or more subjects."
        elif low_count_rooms:
            room_objs = Classroom.query.filter(Classroom.room_id.in_(low_count_rooms)).all()
            r_nums = [r.room_number for r in room_objs]
            warning_msg = f"Rooms {', '.join(r_nums)} have fewer than 15 students. Do you want to add extra benches to any of the classes?"

        return jsonify({
            "success": True,
            "message": f"Seating arrangement generated for {len(allocations_to_save)} students.",
            "allocated": total_allocated,
            "conflicts": 0,
            "warning": warning_msg
        })

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@allocation_bp.route('/api/allocation/session', methods=['GET'])
@admin_required
def get_session_allocation():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@allocation_bp.route('/api/allocation/move', methods=['PUT'])
@admin_required
def move_allocation():
    try:
        data = request.get_json()
        allocation_id = data.get('allocation_id')
        target_seat_id = data.get('target_seat_id')
        mode = data.get('mode', 'single')

        if not allocation_id or not target_seat_id:
            return jsonify({"success": False, "error": "allocation_id and target_seat_id are required"}), 400

        source_alloc = SeatingAllocation.query.get(allocation_id)
        if not source_alloc:
            return jsonify({"success": False, "error": "Allocation not found"}), 404

        usn = source_alloc.usn
        source_seat_id = source_alloc.seat_id

        if mode == 'all':
            # We find all allocations for this student that share this same seat globally
            allocs_to_move = SeatingAllocation.query.filter_by(usn=usn, seat_id=source_seat_id).all()
            target_occupants = SeatingAllocation.query.filter_by(seat_id=target_seat_id).all()
        else:
            # We restrict to the current session's exams
            exam = Exam.query.get(source_alloc.exam_id)
            exams_in_session = Exam.query.filter_by(date=exam.date, session=exam.session).all()
            exam_ids_in_session = [e.id for e in exams_in_session]

            allocs_to_move = SeatingAllocation.query.filter(
                SeatingAllocation.usn == usn,
                SeatingAllocation.seat_id == source_seat_id,
                SeatingAllocation.exam_id.in_(exam_ids_in_session)
            ).all()
            
            target_occupants = SeatingAllocation.query.filter(
                SeatingAllocation.seat_id == target_seat_id,
                SeatingAllocation.exam_id.in_(exam_ids_in_session)
            ).all()

        if target_occupants:
            # Step 1: move source allocations to a temporary non-existent seat (None) to free source_seat_id
            for a in allocs_to_move:
                a.seat_id = None
            db.session.flush()
            
            # Step 2: move target occupants to source seat
            for o in target_occupants:
                o.seat_id = source_seat_id
            db.session.flush()
            
            # Step 3: move source allocations to target seat
            for a in allocs_to_move:
                a.seat_id = target_seat_id
        else:
            # Move to empty seat
            for a in allocs_to_move:
                a.seat_id = target_seat_id

        db.session.commit()
        return jsonify({
            "success": True,
            "message": "Seating arrangement updated successfully."
        })
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@allocation_bp.route('/api/allocation/session', methods=['DELETE'])
@admin_required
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
    except IntegrityError as e:
        db.session.rollback()
        import logging
        logging.error(f"IntegrityError: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first."}), 400
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500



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
        
        is_lab = 'lab' in classroom.room_number.lower()
        L = classroom.left_benches or 0
        M = classroom.middle_benches or 0
        R = 0 if is_lab else (classroom.right_benches or 0)
        spb = classroom.seats_per_bench or 2
        
        # Determine display structure
        if is_lab:
            display_spb = spb * 2 - 1
        elif spb == 2:
            display_spb = 3
        else:
            display_spb = spb
            
        max_benches = max(L, M, R)

        alloc_map = {}
        for a in room_allocations[classroom.room_id]:
            if a.seat:
                alloc_map[(a.seat.bench_number, a.seat.seat_position)] = a

        # Set column widths
        worksheet.set_column(0, 0, 8) # Left Label
        for col in range(1, display_spb + 1):
            worksheet.set_column(col, col, 20) # Left Seats
        worksheet.set_column(display_spb + 1, display_spb + 1, 3) # Spacer 1
        worksheet.set_column(display_spb + 2, display_spb + 2, 8) # Middle Label
        for col in range(display_spb + 3, 2 * display_spb + 3):
            worksheet.set_column(col, col, 20) # Middle Seats
            
        if not is_lab:
            worksheet.set_column(2 * display_spb + 3, 2 * display_spb + 3, 3) # Spacer 2
            worksheet.set_column(2 * display_spb + 4, 2 * display_spb + 4, 8) # Right Label
            for col in range(2 * display_spb + 5, 3 * display_spb + 5):
                worksheet.set_column(col, col, 20) # Right Seats

        # Set Row Heights
        worksheet.set_row(0, 28)
        worksheet.set_row(1, 20)

        # Write Title Row
        title_text = f"Room Number: {classroom.room_number}  |  Session: {date_str} ({session})  |  Total Allocated: {len(room_allocations[classroom.room_id])}"
        max_col = (2 * display_spb + 2) if is_lab else (3 * display_spb + 4)
        worksheet.merge_range(0, 0, 0, max_col, title_text, title_fmt)

        # Write Section Headers
        worksheet.merge_range(1, 0, 1, display_spb, "COLUMN 1 (Left)", left_hdr_fmt)
        worksheet.write(1, display_spb + 1, "", empty_fmt)
        worksheet.merge_range(1, display_spb + 2, 1, 2 * display_spb + 2, "COLUMN 2 (Middle)", mid_hdr_fmt)
        
        if not is_lab:
            worksheet.write(1, 2 * display_spb + 3, "", empty_fmt)
            worksheet.merge_range(1, 2 * display_spb + 4, 1, 3 * display_spb + 4, "COLUMN 3 (Right)", right_hdr_fmt)

        def write_cell(row_idx, base_col, i_idx, max_count, b_num):
            if i_idx < max_count:
                worksheet.write(row_idx, base_col, f"B{b_num}", label_fmt)
                for d_pos in range(1, display_spb + 1):
                    # Check if this d_pos is a visually empty spacer
                    is_empty = False
                    pos = d_pos
                    if is_lab:
                        if d_pos % 2 == 0:
                            is_empty = True
                        else:
                            pos = (d_pos + 1) // 2
                    elif spb == 2:
                        if d_pos == 2:
                            is_empty = True
                        elif d_pos == 3:
                            pos = 2
                            
                    if is_empty:
                        worksheet.write(row_idx, base_col + d_pos, "---", empty_fmt)
                    else:
                        a = alloc_map.get((b_num, pos))
                        if a:
                            subj_text = '' if global_mode else (a.exam.subject if a.exam else '')
                            text_val = f"{a.usn}\n{subj_text}" if subj_text else f"{a.usn}"
                            worksheet.write(row_idx, base_col + d_pos, text_val, get_seat_format(a.student.branch if a.student else None))
                        else:
                            worksheet.write(row_idx, base_col + d_pos, "---", empty_fmt)
            else:
                worksheet.write(row_idx, base_col, "", empty_fmt)
                for d_pos in range(1, display_spb + 1):
                    worksheet.write(row_idx, base_col + d_pos, "", empty_fmt)

        # Write data rows
        for i in range(max_benches):
            row_idx = 2 + i
            worksheet.set_row(row_idx, 36)

            # LEFT
            write_cell(row_idx, 0, i, L, i + 1)
            worksheet.write(row_idx, display_spb + 1, "", empty_fmt) # Spacer 1
            
            # MIDDLE
            write_cell(row_idx, display_spb + 2, i, M, L + i + 1)
            
            # RIGHT
            if not is_lab:
                worksheet.write(row_idx, 2 * display_spb + 3, "", empty_fmt) # Spacer 2
                write_cell(row_idx, 2 * display_spb + 4, i, R, L + M + i + 1)

    workbook.close()
    output.seek(0)
    return output

@reports_bp.route('/api/reports/session/excel', methods=['GET'])
@admin_required
def download_session_excel():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500



def add_pdf_footer(canvas, doc):
    pass

def append_session_pdf_story(date_str, session, allocations, story, styles, global_mode=False):
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    
    # Data processing
    room_allocations = defaultdict(list)
    for a in allocations:
        if a.seat:
            room_allocations[a.seat.room_id].append(a)

    classrooms = Classroom.query.filter(Classroom.room_id.in_(room_allocations.keys())).order_by(Classroom.room_number).all()

    # Styles
    center_bold_12 = ParagraphStyle('CenterBold12', parent=styles['Normal'], fontName='Times-Bold', fontSize=12, alignment=1)
    center_bold_10 = ParagraphStyle('CenterBold10', parent=styles['Normal'], fontName='Times-Bold', fontSize=10, alignment=1)
    right_normal_10 = ParagraphStyle('RightNormal10', parent=styles['Normal'], fontName='Times-Roman', fontSize=10, alignment=2)
    justify_bold_10 = ParagraphStyle('JustifyBold10', parent=styles['Normal'], fontName='Times-Bold', fontSize=10, alignment=4, leading=14)
    
    # Dynamic Semesters
    sems = set()
    for a in allocations:
        if a.student and a.student.sem:
            sems.add(a.student.sem)
            
    def to_roman(num):
        roman_map = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII'}
        return roman_map.get(num, str(num))
        
    sem_strs = [to_roman(s) for s in sorted(sems)]
    sem_text = ", ".join(sem_strs)
    if sem_text:
        sem_title = f"<u>To All {sem_text} Sem Students</u>"
    else:
        sem_title = "<u>To All Students</u>"
        
    # Header
    story.append(Paragraph("Department of Intelligent Computing & Business Systems", center_bold_12))
    story.append(Paragraph("St Joseph Engineering College, Mangaluru – 575028", center_bold_10))
    story.append(Spacer(1, 5))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.black, spaceAfter=5, spaceBefore=5))
    
    # Generation Date
    generation_date = datetime.now().strftime('%d/%m/%Y')
    story.append(Paragraph(f"Date: {generation_date}", right_normal_10))
    story.append(Spacer(1, 15))
    story.append(Paragraph(sem_title, center_bold_12))
    story.append(Spacer(1, 15))
    
    desc_text = "The Seating Arrangement for the upcoming Internal test is given below. Students are required to be seated in their allotted classroom 10 minutes prior to the commencement of the examination."
    story.append(Paragraph(desc_text, justify_bold_10))
    story.append(Spacer(1, 20))
    
    # Table Data
    table_data = [['Room No', 'Section', 'Student USNs', 'Count']]
    
    t_style = [
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Times-BoldItalic'),
        ('FONTNAME', (0, 1), (-1, -1), 'Times-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]
    
    row_idx = 1
    for classroom in classrooms:
        section_allocs = defaultdict(list)
        for a in room_allocations[classroom.room_id]:
            if a.student:
                sec_name = f"{a.student.sem} {a.student.branch}"
                section_allocs[sec_name].append(a)
        
        start_row = row_idx
        sorted_sections = sorted(section_allocs.keys())
        
        for sec_name in sorted_sections:
            usns = sorted(list(set([a.usn for a in section_allocs[sec_name]])))
            if not usns: continue
            min_usn = usns[0]
            max_usn = usns[-1]
            usn_range = f"{min_usn} - {max_usn}" if min_usn != max_usn else min_usn
            count = len(usns)
            
            table_data.append([classroom.room_number, sec_name, usn_range, str(count)])
            row_idx += 1
            
        if row_idx > start_row + 1:
            t_style.append(('SPAN', (0, start_row), (0, row_idx - 1)))
            
    col_widths = [60, 80, 280, 50]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle(t_style))
    
    story.append(t)
    
    # Signatures at the end
    story.append(Spacer(1, 50))
    
    sig_left = Paragraph("<b>Dr Vijetha U / Ms Shruti Patil</b><br/>Internal-Test Coordinators", center_bold_10)
    sig_right = Paragraph("<b>Dr Harivinod N</b><br/>HOD-ICBS", center_bold_10)
    
    sig_data = [[sig_left, sig_right]]
    # Adjust table width to span the page and align columns to left and right appropriately
    sig_table = Table(sig_data, colWidths=[240, 240])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    story.append(sig_table)


@reports_bp.route('/api/reports/session/pdf', methods=['GET'])
@admin_required
def download_session_pdf():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
            .filter(Exam.date == date_val, Exam.session == session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found for this session."}), 404

        output = io.BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=A4,
            leftMargin=50,
            rightMargin=50,
            topMargin=40,
            bottomMargin=80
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@reports_bp.route('/api/reports/all_sessions/excel', methods=['GET'])
@admin_required
def download_all_sessions_excel():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found in the system."}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
@admin_required
def download_all_sessions_pdf():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found in the system."}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
            .filter(Exam.date == target_date, Exam.session == target_session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found in the system."}), 404

        output = io.BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=A4,
            leftMargin=50,
            rightMargin=50,
            topMargin=40,
            bottomMargin=80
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

def get_global_session_keys():
    # Helper to find the largest group of sessions that share the exact same seating pattern
    session_allocs = db.session.query(Exam.date, Exam.session, SeatingAllocation.usn, SeatingAllocation.seat_id).join(Exam, SeatingAllocation.exam_id == Exam.id).all()
    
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
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@allocation_bp.route('/api/allocation/all_sessions', methods=['GET'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@allocation_bp.route('/api/allocation/global_pattern', methods=['GET'])
@admin_required
def get_global_pattern():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found"}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@allocation_bp.route('/api/allocation/generate_all', methods=['POST'])
@admin_required
def generate_all_allocations():
    try:
        data = request.get_json()
        mix_sems = data.get('mix_sems', True)
        
        # 1. Fetch all scheduled exams first
        all_exams = Exam.query.all()
        if not all_exams:
            return jsonify({"success": False, "error": "No exams found in the database. Please create exams first."}), 400

        # Match students to exams across all exams
        exam_to_students = defaultdict(list)
        matched_student_usns = set()

        for exam in all_exams:
            st_list = Student.query.filter_by(sem=exam.sem, branch=exam.branch).all()
            for s in st_list:
                exam_to_students[exam.id].append(s)
                matched_student_usns.add(s.usn)

        # Fallback matching for unmatched branches if needed within the same semester
        all_sems = set(e.sem for e in all_exams if e.sem is not None)
        unmatched_students = Student.query.filter(
            Student.sem.in_(all_sems),
            ~Student.usn.in_(matched_student_usns)
        ).all()
        unmatched_exams = [e for e in all_exams if len(exam_to_students[e.id]) == 0]
        if unmatched_students and unmatched_exams:
            unmatched_by_branch = defaultdict(list)
            for s in unmatched_students:
                unmatched_by_branch[s.branch].append(s)
            for branch, st_list in unmatched_by_branch.items():
                sem_val = st_list[0].sem
                target_exam = next((e for e in unmatched_exams if e.sem == sem_val), unmatched_exams[0])
                for s in st_list:
                    exam_to_students[target_exam.id].append(s)
                    matched_student_usns.add(s.usn)

        students = Student.query.filter(Student.usn.in_(matched_student_usns)).all() if matched_student_usns else []
        if not students:
            return jsonify({"success": False, "error": "No students found matching the scheduled exams."}), 400
            
        # 2. Group students for generate_all
        students_by_group = defaultdict(list)
        student_details = {} # usn -> (dummy_exam_id, dummy_subject)
        group_to_subject = defaultdict(set)
        
        seen_usns = set()
        for exam in all_exams:
            st_list = exam_to_students[exam.id]
            for s in st_list:
                group_key = (s.sem, s.branch)
                if s.usn not in seen_usns:
                    students_by_group[group_key].append(s)
                    student_details[s.usn] = (None, None)
                    seen_usns.add(s.usn)
                group_to_subject[group_key].add(f"{exam.date}_{exam.session}_{exam.subject}")
            
        from allocation_logic import compute_allocations
        success, message, _, student_to_seat, extra_seats = compute_allocations(
            students_by_group, student_details, group_to_subject, "GLOBAL", mix_sems
        )
        
        if not success:
            return jsonify({
                "success": False,
                "error": message,
                "extra_seats": extra_seats
            }), 400
                        
        # 3. Clear all allocations
        SeatingAllocation.query.delete()
        db.session.commit()
        
        # 4. Map students to their exams
        allocations_to_save = []
        for exam in all_exams:
            st_list = exam_to_students[exam.id]
            for s in st_list:
                if s.usn in student_to_seat:
                    allocations_to_save.append(SeatingAllocation(
                        usn=s.usn,
                        seat_id=student_to_seat[s.usn],
                        exam_id=exam.id
                    ))
                    
        db.session.bulk_save_objects(allocations_to_save)
        db.session.commit()
        
        room_counts = defaultdict(int)
        seat_ids = list(set(student_to_seat.values()))
        if seat_ids:
            seats_assigned = Seat.query.filter(Seat.seat_id.in_(seat_ids)).all()
            for s in seats_assigned:
                room_counts[s.room_id] += 1
                
        low_count_rooms = [r for r, count in room_counts.items() if count < 15]
        warning_msg = None
        
        if low_count_rooms:
            room_objs = Classroom.query.filter(Classroom.room_id.in_(low_count_rooms)).all()
            r_nums = [r.room_number for r in room_objs]
            warning_msg = f"Rooms {', '.join(r_nums)} have fewer than 15 students. Do you want to add extra benches to any of the classes?"
        
        return jsonify({
            "success": True,
            "message": f"Global seating generated successfully! {len(allocations_to_save)} allocations made.",
            "allocated": len(allocations_to_save),
            "warning": warning_msg
        })

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500
@allocation_bp.route('/api/allocation/detect_mode', methods=['GET'])
@admin_required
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
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred", "mode": "single"}), 500


@students_bp.route('/api/student/seating/<usn>', methods=['GET'])
def get_student_seating(usn):
    try:
        allocations = SeatingAllocation.query.filter(db.func.lower(SeatingAllocation.usn) == usn.lower()).all()
        
        if not allocations:
            return jsonify({"message": "No seating allocation found for this USN"}), 404
            
        results = []
        seen_exams = set()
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
            
            # Create a unique key for deduplication
            unique_key = (exam.subject, date_str, session_str)
            if unique_key in seen_exams:
                continue
            seen_exams.add(unique_key)
            
            results.append({
                "student_name": student.name,
                "usn": student.usn,
                "subject_name": exam.subject,
                "exam_date": date_str,
                "session": session_str,
                "room_number": classroom.room_number,
                "bench_column": bench_column,
                "seat_label": seat_label,
                "pos_label": pos_label,
                "raw_date": exam.date.strftime('%Y-%m-%d') if exam.date else '',
                "raw_session": exam.session or 'FN',
                "room_id": classroom.room_id
            })
            
        if not results:
            return jsonify({"message": "No seating allocation found for this USN"}), 404
            
        return jsonify(results), 200
        
    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


def generate_word_document(date_str, session, allocations, global_mode=False):
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    import io
    from collections import defaultdict
    from datetime import datetime

    doc = Document()
    
    # Change margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    def add_centered_bold(text, size):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(size)
        return p

    add_centered_bold("Department of Intelligent Computing & Business Systems", 12)
    add_centered_bold("St Joseph Engineering College, Mangaluru – 575028", 10)
    
    # Add a line
    p = doc.add_paragraph()
    p_format = p.paragraph_format
    p_format.space_after = Pt(2)
    run = p.add_run('_' * 80)
    run.font.size = Pt(10)
    
    # Date
    generation_date = datetime.now().strftime('%d/%m/%Y')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(f"Date: {generation_date}")
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)

    # Dynamic Semesters
    sems = set()
    for a in allocations:
        if a.student and a.student.sem:
            sems.add(a.student.sem)
            
    def to_roman(num):
        roman_map = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII'}
        return roman_map.get(num, str(num))
        
    sem_strs = [to_roman(s) for s in sorted(sems)]
    sem_text = ", ".join(sem_strs)
    if sem_text:
        sem_title = f"To All {sem_text} Sem Students"
    else:
        sem_title = "To All Students"
        
    p = add_centered_bold(sem_title, 12)
    p.runs[0].underline = True
    
    # Description
    desc_text = "The Seating Arrangement for the upcoming Internal test is given below. Students are required to be seated in their allotted classroom 10 minutes prior to the commencement of the examination."
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(desc_text)
    run.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    
    # Process Data
    room_allocations = defaultdict(list)
    for a in allocations:
        if a.seat:
            room_allocations[a.seat.room_id].append(a)

    classrooms = Classroom.query.filter(Classroom.room_id.in_(room_allocations.keys())).order_by(Classroom.room_number).all()
    
    # Calculate rows
    table_data = []
    for classroom in classrooms:
        section_allocs = defaultdict(list)
        for a in room_allocations[classroom.room_id]:
            if a.student:
                sec_name = f"{a.student.sem} {a.student.branch}"
                section_allocs[sec_name].append(a)
                
        sorted_sections = sorted(section_allocs.keys())
        room_rows = []
        for sec_name in sorted_sections:
            usns = sorted([a.usn for a in section_allocs[sec_name]])
            if not usns: continue
            min_usn = usns[0]
            max_usn = usns[-1]
            usn_range = f"{min_usn} - {max_usn}" if min_usn != max_usn else min_usn
            count = len(usns)
            room_rows.append([sec_name, usn_range, str(count)])
        
        if room_rows:
            table_data.append({'room': classroom.room_number, 'rows': room_rows})
            
    # Create Table
    num_rows = sum(len(r['rows']) for r in table_data) + 1
    table = doc.add_table(rows=num_rows, cols=4)
    table.style = 'Table Grid'
    
    # Header
    headers = ['Room No', 'Section', 'Student USNs', 'Count']
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        run = cell.paragraphs[0].runs[0]
        run.bold = True
        run.font.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        
    current_row = 1
    for r_data in table_data:
        start_row = current_row
        room_no = r_data['room']
        for row_info in r_data['rows']:
            if current_row == start_row:
                table.cell(current_row, 0).text = room_no
            
            table.cell(current_row, 1).text = row_info[0]
            table.cell(current_row, 2).text = row_info[1]
            table.cell(current_row, 3).text = row_info[2]
            
            # Format cells
            for j in range(1, 4):
                run = table.cell(current_row, j).paragraphs[0].runs[0]
                run.bold = True if j == 1 else False
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)
                table.cell(current_row, j).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            if current_row == start_row:
                run = table.cell(current_row, 0).paragraphs[0].runs[0]
                run.bold = True
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)
                table.cell(current_row, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                
            current_row += 1
            
        # Merge Room cells
        if len(r_data['rows']) > 1:
            table.cell(start_row, 0).merge(table.cell(current_row - 1, 0))
            
    doc.add_paragraph("")
    doc.add_paragraph("")
    
    # Signatures
    table_sig = doc.add_table(rows=1, cols=2)
    cell_left = table_sig.cell(0, 0)
    p = cell_left.paragraphs[0]
    p.add_run("Dr Vijetha U / Ms Shruti Patil\n").bold = True
    p.add_run("Internal-Test Coordinators")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    
    cell_right = table_sig.cell(0, 1)
    p2 = cell_right.paragraphs[0]
    p2.add_run("Dr Harivinod N\n").bold = True
    p2.add_run("HOD-ICBS")
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output

@reports_bp.route('/api/reports/session/word', methods=['GET'])
@admin_required
def download_session_word():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
            .filter(Exam.date == date_val, Exam.session == session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found for this session."}), 404

        output = generate_word_document(date_str, session, allocations)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.docx"
        )

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@reports_bp.route('/api/reports/all_sessions/word', methods=['GET'])
@admin_required
def download_all_sessions_word():
    try:
        global_keys = get_global_session_keys()
        if not global_keys:
            return jsonify({"success": False, "error": "No global allocations found in the system."}), 404
            
        target_date, target_session = global_keys[0]
        
        allocations = SeatingAllocation.query\
            .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
            .filter(Exam.date == target_date, Exam.session == target_session)\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found in the system."}), 404

        output = generate_word_document("All Days", "Global", allocations, global_mode=True)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=f"global_seating_arrangement.docx"
        )

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500
