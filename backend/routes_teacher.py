from sqlalchemy.exc import IntegrityError
from flask import Blueprint, request, jsonify, send_file
from models import db, Teacher, Classroom, SeatingAllocation, InvigilationDuty, Exam, Seat
from auth_utils import hash_password, admin_required
import pandas as pd
from collections import defaultdict
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from sqlalchemy import func, or_
from file_validation import is_valid_excel_file
from extensions import limiter

teachers_bp = Blueprint('teachers', __name__)
invigilation_bp = Blueprint('invigilation', __name__)

@teachers_bp.route('/api/teachers', methods=['GET'])
@admin_required
def get_teachers():
    teachers = Teacher.query.all()
    return jsonify([t.to_dict() for t in teachers]), 200

@teachers_bp.route('/api/teachers', methods=['POST'])
@admin_required
def add_teacher():
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')

        if not name or not email or not password:
            return jsonify({"success": False, "error": "Name, email, and password are required"}), 400

        if Teacher.query.filter_by(email=email).first():
            return jsonify({"success": False, "error": "Teacher with this email already exists"}), 400

        new_teacher = Teacher()
        new_teacher.name = name
        new_teacher.email = email
        new_teacher.password_hash = hash_password(password)
        
        db.session.add(new_teacher)
        db.session.commit()
        
        return jsonify({"success": True, "message": "Teacher added successfully", "teacher": new_teacher.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error adding teacher: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to add teacher"}), 500

@teachers_bp.route('/api/teachers/<int:teacher_id>/password', methods=['PUT'])
@admin_required
def update_teacher_password(teacher_id):
    try:
        data = request.get_json()
        new_password = data.get('password', '')
        
        if not new_password or len(new_password) < 6:
            return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400
            
        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return jsonify({"success": False, "error": "Teacher not found"}), 404
            
        teacher.password_hash = hash_password(new_password)
        db.session.commit()
        
        return jsonify({"success": True, "message": "Teacher password updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error updating teacher password: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to update teacher password"}), 500

@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['PUT'])
@admin_required
def update_teacher_details(teacher_id):
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return jsonify({"success": False, "error": "Teacher not found"}), 404
            
        if name:
            teacher.name = name
        if email:
            existing = Teacher.query.filter(Teacher.email == email, Teacher.teacher_id != teacher_id).first()
            if existing:
                return jsonify({"success": False, "error": "Username/Email already in use"}), 400
            teacher.email = email
            
        if password:
            if len(password) < 6:
                return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400
            teacher.password_hash = hash_password(password)
            
        db.session.commit()
        return jsonify({"success": True, "message": "Teacher updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error updating teacher details: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to update teacher"}), 500



@teachers_bp.route('/api/teachers/all', methods=['DELETE'])
@admin_required
def delete_all_teachers():
    try:
        InvigilationDuty.query.delete(synchronize_session=False)
        Exam.query.update({"teacher_id": None}, synchronize_session=False)
        count = Teacher.query.delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"success": True, "message": f"Successfully deleted all {count} teacher(s)."}), 200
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

@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['DELETE'])
@admin_required
def delete_teacher(teacher_id):
    try:
        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return jsonify({"success": False, "error": "Teacher not found"}), 404
            
        # Clean up associated invigilation duties and exam references
        InvigilationDuty.query.filter_by(teacher_id=teacher_id).delete(synchronize_session=False)
        Exam.query.filter_by(teacher_id=teacher_id).update({"teacher_id": None}, synchronize_session=False)
        
        db.session.delete(teacher)
        db.session.commit()
        return jsonify({"success": True, "message": "Teacher deleted successfully"})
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

@teachers_bp.route('/api/teachers/template', methods=['GET'])
def download_teacher_template():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side
        import io

        wb = Workbook()
        ws = wb.active
        ws.title = "Teachers"

        headers = ["Faculty Name", "Initial"]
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

        ws.column_dimensions['A'].width = 30
        ws.column_dimensions['B'].width = 16

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='teacher_template.xlsx'
        )
    except Exception as e:
        import logging
        logging.error(f"Error generating teacher template: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "Failed to generate teacher template"}), 500


@teachers_bp.route('/api/teachers/upload', methods=['POST'])
@limiter.limit('5 per minute')
@admin_required
def upload_teachers():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file part"}), 400
        file = request.files['file']
        
        is_valid, error_msg = is_valid_excel_file(file)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400
        file_content = file.read()
        import io
        df = pd.read_excel(io.BytesIO(file_content))
        
        if len(df.columns) < 1:
            return jsonify({"success": False, "error": "Excel must contain at least one column for Teacher Name"}), 400
            
        orig_cols = list(df.columns)
        name_col = orig_cols[0]
        init_col = orig_cols[1] if len(orig_cols) > 1 else None
        email_col = orig_cols[2] if len(orig_cols) > 2 else None
            
        existing_emails = {t.email for t in Teacher.query.with_entities(Teacher.email).all()}
        default_hash = hash_password('password123')
        added_count = 0
        for _, row in df.iterrows():
            if pd.isna(row[name_col]):
                continue
            name = str(row[name_col]).strip()
            
            if email_col and not pd.isna(row[email_col]):
                email = str(row[email_col]).strip()
            elif init_col and not pd.isna(row[init_col]):
                email = f"{str(row[init_col]).strip().lower()}@example.com"
            else:
                email = f"{name.replace(' ', '').lower()}@example.com"
            
            if not name or not email:
                continue
                
            # Check if teacher exists
            if email not in existing_emails:
                teacher = Teacher(
                    name=name,
                    email=email,
                    password_hash=default_hash  # Use pre-computed hash
                )
                db.session.add(teacher)
                existing_emails.add(email)
                added_count += 1
                
        db.session.commit()
        return jsonify({"success": True, "message": f"{added_count} teachers uploaded successfully!"})
        
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@invigilation_bp.route('/api/invigilation/allocate', methods=['POST'])
@admin_required
def allocate_invigilation():
    try:
        data = request.json or {}
        mode = data.get('mode', 'single') # 'all' or 'single'
        session_key = data.get('session_key')
        
        if mode == 'single' and not session_key:
            return jsonify({"success": False, "error": "Session key required for single mode"}), 400
            
        # 1. Determine which rooms are used PER session with ONE fast SQL join query
        results = db.session.query(
            Exam.date, Exam.session, Seat.room_id
        ).join(
            SeatingAllocation, SeatingAllocation.exam_id == Exam.id
        ).join(
            Seat, SeatingAllocation.seat_id == Seat.seat_id
        ).filter(
            Exam.date.isnot(None),
            Exam.session.isnot(None),
            Seat.room_id.isnot(None)
        ).distinct().all()

        session_rooms = defaultdict(set)
        for exam_date, exam_session, room_id in results:
            s_key = f"{exam_date.strftime('%Y-%m-%d')}_{exam_session}"
            session_rooms[s_key].add(room_id)
                
        if mode == 'all':
            if not session_rooms:
                return jsonify({"success": False, "error": "No rooms are currently allocated for exams."}), 400
            target_sessions = sorted(list(session_rooms.keys()))
        else:
            if session_key not in session_rooms:
                return jsonify({"success": False, "error": "No seating allocations found for this session."}), 400
            target_sessions = [session_key]
            
        # 2. Delete existing duties for target sessions in one bulk query
        InvigilationDuty.query.filter(InvigilationDuty.session_key.in_(target_sessions)).delete(synchronize_session=False)
        
        # Also delete any old 'GLOBAL' duties to prevent duplicates
        if mode == 'all':
            InvigilationDuty.query.filter_by(session_key='GLOBAL').delete(synchronize_session=False)
        
        # 3. Get all teachers and their current total duty counts
        teachers = Teacher.query.all()
        if not teachers:
            return jsonify({"success": False, "error": "No teachers available. Please upload teachers first."}), 400
            
        # Count existing duties per teacher across ALL sessions to ensure global fairness
        duty_counts = {t.teacher_id: 0 for t in teachers}
        existing_duty_counts = db.session.query(
            InvigilationDuty.teacher_id, func.count(InvigilationDuty.id)
        ).group_by(InvigilationDuty.teacher_id).all()
        for t_id, cnt in existing_duty_counts:
            if t_id in duty_counts:
                duty_counts[t_id] = cnt
                
        # 4. Assign one teacher per used room for each target session
        # Ensure fairness and that no teacher is assigned to multiple rooms in the SAME session
        allocations = []
        
        for s_key in target_sessions:
            assigned_in_this_session = set()
            for room_id in sorted(list(session_rooms[s_key])):
                # Pick teacher with minimum overall duties who is NOT yet assigned in this session
                candidates = [t_id for t_id in duty_counts if t_id not in assigned_in_this_session]
                if not candidates:
                    candidates = list(duty_counts.keys())
                
                best_teacher_id = min(candidates, key=duty_counts.get)
                assigned_in_this_session.add(best_teacher_id)
                
                duty = InvigilationDuty(
                    teacher_id=best_teacher_id,
                    room_id=room_id,
                    session_key=s_key
                )
                allocations.append(duty)
                db.session.add(duty)
                
                duty_counts[best_teacher_id] += 1
                
        db.session.commit()
        return jsonify({"success": True, "message": f"Allocated {len(allocations)} invigilators across {len(target_sessions)} session(s)."})
        
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@invigilation_bp.route('/api/invigilation', methods=['GET'])
@admin_required
def get_invigilation():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        query = InvigilationDuty.query.options(
            db.joinedload(InvigilationDuty.teacher),
            db.joinedload(InvigilationDuty.room)
        )
        if session_key == 'GLOBAL':
            duties = query.order_by(InvigilationDuty.session_key, InvigilationDuty.room_id).all()
        else:
            duties = query.filter_by(session_key=session_key).all()
        return jsonify([d.to_dict() for d in duties]), 200
    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@invigilation_bp.route('/api/invigilation/<int:duty_id>', methods=['PUT'])
@admin_required
def edit_invigilation(duty_id):
    try:
        data = request.json
        new_teacher_id = data.get('teacher_id')
        if not new_teacher_id:
            return jsonify({"success": False, "error": "Teacher ID required"}), 400
            
        duty = InvigilationDuty.query.get(duty_id)
        if not duty:
            return jsonify({"success": False, "error": "Duty not found"}), 404
            
        duty.teacher_id = new_teacher_id
        db.session.commit()
        return jsonify({"success": True, "message": "Invigilator updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@invigilation_bp.route('/api/invigilation/session/<session_key>', methods=['DELETE'])
@admin_required
def delete_invigilation_session(session_key):
    try:
        if session_key == 'GLOBAL':
            # Delete all duties if mode was 'all' and they want to clear everything, 
            # or maybe just delete duties that actually have 'GLOBAL' (though they have specific keys now)
            deleted_count = InvigilationDuty.query.delete()
        else:
            deleted_count = InvigilationDuty.query.filter_by(session_key=session_key).delete()
            
        db.session.commit()
        return jsonify({
            "success": True,
            "message": f"Successfully removed {deleted_count} invigilation duties for session {session_key.replace('_', ' ')}",
            "deleted_count": deleted_count
        }), 200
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



@invigilation_bp.route('/api/reports/invigilation/pdf', methods=['GET'])
@admin_required
def download_invigilation_pdf():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        
        if session_key == 'GLOBAL':
            duties = InvigilationDuty.query.all()
        else:
            duties = InvigilationDuty.query.filter_by(session_key=session_key).all()
        
        if not duties:
            return jsonify({"success": False, "error": "No invigilation duties found for this session."}), 404

        import datetime
        from collections import defaultdict
        
        fn_data = defaultdict(dict) # date -> {room: initials}
        an_data = defaultdict(dict) # date -> {room: initials}
        rooms_set = set()
        teachers_map = {} # initials -> name
        
        for d in duties:
            s_key = d.session_key or ''
            parts = s_key.split('_', 1)
            date_str = parts[0]
            sess_str = parts[1] if len(parts) > 1 else 'Unknown'
            
            try:
                dt = datetime.datetime.strptime(date_str, '%Y-%m-%d')
                formatted_date = dt.strftime('%d/%m/%Y, %A')
                # Remove leading zero from day if present to simulate %-d
                if formatted_date.startswith('0'):
                    formatted_date = formatted_date[1:]
            except:
                formatted_date = date_str
            
            room_no = d.room.room_number if d.room else 'Unknown'
            rooms_set.add(room_no)
            
            raw_name = d.teacher.name if d.teacher else 'Unknown'
            raw_email = d.teacher.email.split('@')[0] if (d.teacher and d.teacher.email) else ''
            
            if 0 < len(raw_name) <= 4 and len(raw_email) > 4:
                initials = raw_name.upper()
                full_name = raw_email.upper()
            elif 0 < len(raw_email) <= 4 and len(raw_name) > 4:
                initials = raw_email.upper()
                full_name = raw_name.upper()
            else:
                clean_name = raw_name.upper().replace('DR. ', '').replace('DR ', '').replace('MR. ', '').replace('MR ', '').replace('MS. ', '').replace('MS ', '')
                initials = "".join([part[0].upper() for part in clean_name.split() if part])[:3]
                if not initials:
                    initials = 'UKN'
                full_name = raw_name.upper()
                
            teachers_map[initials] = full_name
            
            if sess_str == 'FN' or sess_str == 'MN':
                fn_data[formatted_date][room_no] = initials
            elif sess_str == 'AN':
                an_data[formatted_date][room_no] = initials
                
        sorted_rooms = sorted(list(rooms_set))
        
        # Sort dates based on actual datetime instead of string
        def sort_dates(date_keys):
            parsed = []
            for k in date_keys:
                try:
                    dt = datetime.datetime.strptime(k.split(',')[0], '%d/%m/%Y')
                    parsed.append((dt, k))
                except:
                    parsed.append((datetime.datetime.max, k))
            return [x[1] for x in sorted(parsed, key=lambda x: x[0])]

        sorted_fn_dates = sort_dates(list(fn_data.keys()))
        sorted_an_dates = sort_dates(list(an_data.keys()))

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=25, bottomMargin=25)
        elements = []
        
        styles = getSampleStyleSheet()
        
        center_style = ParagraphStyle(name='Center', alignment=1, fontSize=11, fontName='Helvetica-Bold')
        elements.append(Paragraph("Department of Intelligent Computing & Business Systems", center_style))
        elements.append(Paragraph("St Joseph Engineering College, Mangaluru-575028", center_style))
        elements.append(Spacer(1, 10))
        
        # Fetch related exams for dynamic intro
        exam_dates = list(set([d.session_key.split('_')[0] for d in duties if d.session_key and '_' in d.session_key]))
        exam_sessions = list(set([d.session_key.split('_')[1] for d in duties if d.session_key and '_' in d.session_key]))
        
        right_style = ParagraphStyle(name='Right', alignment=2, fontSize=11, fontName='Helvetica')
        elements.append(Paragraph(f"Date:{datetime.datetime.now().strftime('%d/%m/%Y')}", right_style))
        elements.append(Spacer(1, 5))
        
        title_style = ParagraphStyle(name='Title', alignment=1, fontSize=14, fontName='Helvetica-Bold')
        elements.append(Paragraph("Intradepartmental Communication", title_style))
        elements.append(Spacer(1, 10))
        
        related_exams = Exam.query.filter(Exam.date.in_(exam_dates), Exam.session.in_(exam_sessions)).all()
        
        sems = sorted(list(set(str(e.sem) for e in related_exams if e.sem)))
        branches = sorted(list(set(e.branch for e in related_exams if e.branch)))
        
        sem_str = " / ".join([f"{s}th Semester" for s in sems]) if sems else "Semester Unknown"
        branch_str = ", ".join(branches) if branches else "Unknown Branches"
        
        intro_text = (f"The following are the invigilation duties for the Internal Test for {sem_str} {branch_str}. "
                      "All Invigilators are requested to be present in the ICBS Meeting room 15 minutes before the commencement of the Test.")
        justify_style = ParagraphStyle(name='Justify', alignment=4, fontSize=10, fontName='Helvetica')
        elements.append(Paragraph(intro_text, justify_style))
        elements.append(Spacer(1, 10))
        
        def generate_session_table(title, session_data, sorted_dates, sorted_rooms):
            if not sorted_dates:
                return None
            
            table_data = []
            row1 = ["Date and Time", title] + [""] * (len(sorted_rooms) - 1)
            table_data.append(row1)
            
            row2 = [""] + sorted_rooms
            table_data.append(row2)
            
            for date_str in sorted_dates:
                row = [date_str]
                for room in sorted_rooms:
                    row.append(session_data[date_str].get(room, ""))
                table_data.append(row)
                
            total_available_width = 480
            col_width = (total_available_width - 120) / max(1, len(sorted_rooms))
            
            t = Table(table_data, colWidths=[120] + [col_width]*len(sorted_rooms))
            t.setStyle(TableStyle([
                ('SPAN', (1, 0), (-1, 0)),
                ('SPAN', (0, 0), (0, 1)),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, 1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
            ]))
            return t

        if fn_data:
            t = generate_session_table("Morning Session (9:30 am - 11:00 am)", fn_data, sorted_fn_dates, sorted_rooms)
            if t:
                elements.append(t)
                elements.append(Spacer(1, 10))
                
        if an_data:
            t = generate_session_table("Afternoon Session (2:30 pm - 4:00 pm)", an_data, sorted_an_dates, sorted_rooms)
            if t:
                elements.append(t)
                elements.append(Spacer(1, 10))

        instructions_text = ("Invigilators are requested to be present in the classroom 10 minutes before the commencement of the test. "
                             "They are also requested not to allow the students to enter the examination hall after 9.25 am for the forenoon session and "
                             "after 2.25 pm for the afternoon session. No student is allowed to leave the examination hall before 30 minutes of "
                             "commencing the test. Faculty are also requested to ensure that the students fill in the details on the cover page of "
                             "the blue book and USN, on top of the question paper. The internal squad team will be visiting during the internal tests.<br/>"
                             "Invigilators are requested to arrange the books according to the USN while returning. Also keep the books of "
                             "absentees in its right place.")
        elements.append(Paragraph(instructions_text, justify_style))
        elements.append(Spacer(1, 10))
        
        bold_left = ParagraphStyle(name='BoldLeft', alignment=0, fontSize=10, fontName='Helvetica-Bold')
        elements.append(Paragraph("Staff Initials:", bold_left))
        elements.append(Spacer(1, 5))
        
        staff_list = sorted([(k, v) for k, v in teachers_map.items()], key=lambda x: x[0])
        staff_table_data = [["INIT", "NAME", "INIT", "NAME", "INIT", "NAME"]]
        
        staff_style = ParagraphStyle(name='StaffName', fontSize=9, fontName='Helvetica')
        for i in range(0, len(staff_list), 3):
            row = []
            for j in range(3):
                if i + j < len(staff_list):
                    row.extend([
                        staff_list[i+j][0], 
                        Paragraph(staff_list[i+j][1], staff_style)
                    ])
                else:
                    row.extend(["", ""])
            staff_table_data.append(row)
            
        staff_t = Table(staff_table_data, colWidths=[40, 138, 40, 138, 40, 138])
        staff_t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(staff_t)
        elements.append(Spacer(1, 25))
        
        sig_data = [
            ["Dr Vijetha U/ Ms Shruti Patil", "Dr Harivinod N"],
            ["Internal-Test Coordinators", "HOD-ICBS"]
        ]
        sig_t = Table(sig_data, colWidths=[250, 250])
        sig_t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
        ]))
        elements.append(sig_t)
        
        doc.build(elements)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Invigilation_Report_{session_key}.pdf",
            mimetype='application/pdf'
        )

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@invigilation_bp.route('/api/reports/invigilation/word', methods=['GET'])
@admin_required
def download_invigilation_word():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        
        if session_key == 'GLOBAL':
            duties = InvigilationDuty.query.all()
        else:
            duties = InvigilationDuty.query.filter_by(session_key=session_key).all()
        
        if not duties:
            return jsonify({"success": False, "error": "No invigilation duties found for this session."}), 404

        import datetime
        from collections import defaultdict
        import docx
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        
        fn_data = defaultdict(dict)
        an_data = defaultdict(dict)
        rooms_set = set()
        teachers_map = {}
        
        for d in duties:
            s_key = d.session_key or ''
            parts = s_key.split('_', 1)
            date_str = parts[0]
            sess_str = parts[1] if len(parts) > 1 else 'Unknown'
            
            try:
                dt = datetime.datetime.strptime(date_str, '%Y-%m-%d')
                formatted_date = dt.strftime('%d/%m/%Y, %A')
                if formatted_date.startswith('0'):
                    formatted_date = formatted_date[1:]
            except:
                formatted_date = date_str
            
            room_no = d.room.room_number if d.room else 'Unknown'
            rooms_set.add(room_no)
            
            raw_name = d.teacher.name if d.teacher else 'Unknown'
            raw_email = d.teacher.email.split('@')[0] if (d.teacher and d.teacher.email) else ''
            
            if 0 < len(raw_name) <= 4 and len(raw_email) > 4:
                initials = raw_name.upper()
                full_name = raw_email.upper()
            elif 0 < len(raw_email) <= 4 and len(raw_name) > 4:
                initials = raw_email.upper()
                full_name = raw_name.upper()
            else:
                clean_name = raw_name.upper().replace('DR. ', '').replace('DR ', '').replace('MR. ', '').replace('MR ', '').replace('MS. ', '').replace('MS ', '')
                initials = "".join([part[0].upper() for part in clean_name.split() if part])[:3]
                if not initials:
                    initials = 'UKN'
                full_name = raw_name.upper()
                
            teachers_map[initials] = full_name
            
            if sess_str == 'FN' or sess_str == 'MN':
                fn_data[formatted_date][room_no] = initials
            elif sess_str == 'AN':
                an_data[formatted_date][room_no] = initials
                
        sorted_rooms = sorted(list(rooms_set))
        
        def sort_dates(date_keys):
            parsed = []
            for k in date_keys:
                try:
                    dt = datetime.datetime.strptime(k.split(',')[0], '%d/%m/%Y')
                    parsed.append((dt, k))
                except:
                    parsed.append((datetime.datetime.max, k))
            return [x[1] for x in sorted(parsed, key=lambda x: x[0])]

        sorted_fn_dates = sort_dates(list(fn_data.keys()))
        sorted_an_dates = sort_dates(list(an_data.keys()))

        doc = docx.Document()
        
        # Headers
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("Department of Intelligent Computing & Business Systems\nSt Joseph Engineering College, Mangaluru-575028")
        run.bold = True
        run.font.size = Pt(11)

        p_date = doc.add_paragraph()
        p_date.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p_date.add_run(f"Date: {datetime.datetime.now().strftime('%d/%m/%Y')}").font.size = Pt(11)

        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("Intradepartmental Communication")
        run_title.bold = True
        run_title.font.size = Pt(14)

        # Related exams
        exam_dates = list(set([d.session_key.split('_')[0] for d in duties if d.session_key and '_' in d.session_key]))
        exam_sessions = list(set([d.session_key.split('_')[1] for d in duties if d.session_key and '_' in d.session_key]))
        
        related_exams = Exam.query.filter(Exam.date.in_(exam_dates), Exam.session.in_(exam_sessions)).all()
        sems = sorted(list(set(str(e.sem) for e in related_exams if e.sem)))
        branches = sorted(list(set(e.branch for e in related_exams if e.branch)))
        
        sem_str = " / ".join([f"{s}th Semester" for s in sems]) if sems else "Semester Unknown"
        branch_str = ", ".join(branches) if branches else "Unknown Branches"
        
        intro_text = (f"The following are the invigilation duties for the Internal Test for {sem_str} {branch_str}. "
                      "All Invigilators are requested to be present in the ICBS Meeting room 15 minutes before the commencement of the Test.")
        
        p_intro = doc.add_paragraph(intro_text)
        p_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
        def generate_session_table(title, session_data, sorted_dates, sorted_rooms):
            if not sorted_dates:
                return
            
            p_session = doc.add_paragraph()
            p_session.add_run(title).bold = True
            
            table = doc.add_table(rows=2, cols=len(sorted_rooms) + 1)
            table.style = 'Table Grid'
            
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = "Date and Time"
            for i, room in enumerate(sorted_rooms):
                hdr_cells[i+1].text = room
                
            for date_str in sorted_dates:
                row_cells = table.add_row().cells
                row_cells[0].text = date_str
                for i, room in enumerate(sorted_rooms):
                    row_cells[i+1].text = session_data[date_str].get(room, "")
            
            doc.add_paragraph()

        if fn_data:
            generate_session_table("Morning Session (9:30 am - 11:00 am)", fn_data, sorted_fn_dates, sorted_rooms)
                
        if an_data:
            generate_session_table("Afternoon Session (2:30 pm - 4:00 pm)", an_data, sorted_an_dates, sorted_rooms)

        instructions_text = ("Invigilators are requested to be present in the classroom 10 minutes before the commencement of the test. "
                             "They are also requested not to allow the students to enter the examination hall after 9.25 am for the forenoon session and "
                             "after 2.25 pm for the afternoon session. No student is allowed to leave the examination hall before 30 minutes of "
                             "commencing the test. Faculty are also requested to ensure that the students fill in the details on the cover page of "
                             "the blue book and USN, on top of the question paper. The internal squad team will be visiting during the internal tests.\n"
                             "Invigilators are requested to arrange the books according to the USN while returning. Also keep the books of "
                             "absentees in its right place.")
        p_inst = doc.add_paragraph(instructions_text)
        p_inst.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        p_staff = doc.add_paragraph()
        p_staff.add_run("Staff Initials:").bold = True

        staff_list = sorted([(k, v) for k, v in teachers_map.items()], key=lambda x: x[0])
        staff_table = doc.add_table(rows=1, cols=6)
        staff_table.style = 'Table Grid'
        hdr_cells = staff_table.rows[0].cells
        hdr_cells[0].text = "INIT"
        hdr_cells[1].text = "NAME"
        hdr_cells[2].text = "INIT"
        hdr_cells[3].text = "NAME"
        hdr_cells[4].text = "INIT"
        hdr_cells[5].text = "NAME"

        for i in range(0, len(staff_list), 3):
            row_cells = staff_table.add_row().cells
            for j in range(3):
                if i + j < len(staff_list):
                    row_cells[j*2].text = staff_list[i+j][0]
                    row_cells[j*2+1].text = staff_list[i+j][1]
                
        doc.add_paragraph()
        doc.add_paragraph()

        sig_table = doc.add_table(rows=2, cols=2)
        sig_table.cell(0,0).text = "Dr Vijetha U/ Ms Shruti Patil"
        sig_table.cell(0,1).text = "Dr Harivinod N"
        sig_table.cell(0,1).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        sig_table.cell(1,0).text = "Internal-Test Coordinators"
        sig_table.cell(1,1).text = "HOD-ICBS"
        sig_table.cell(1,1).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        
        for row in sig_table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True

        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Invigilation_Report_{session_key}.docx",
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


@invigilation_bp.route('/api/reports/invigilation/excel', methods=['GET'])
@admin_required
def download_invigilation_excel():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        
        if session_key == 'GLOBAL':
            duties = InvigilationDuty.query.all()
        else:
            duties = InvigilationDuty.query.filter_by(session_key=session_key).all()
        
        if not duties:
            return jsonify({"success": False, "error": "No invigilation duties found for this session."}), 404

        import pandas as pd
        import io
        
        data = []
        for d in duties:
            s_key = d.session_key or 'Unknown'
            # Format session nicely
            s_key_formatted = s_key.replace('_', ' - ') if s_key else 'Unknown'
            
            data.append({
                "Session": s_key_formatted,
                "Room Number": d.room.room_number if d.room else 'Unknown',
                "Invigilator Name": d.teacher.name if d.teacher else 'Unknown',
                "Invigilator Email": d.teacher.email if d.teacher else ''
            })
            
        df = pd.DataFrame(data)
        
        # Sort by Session, then Room Number
        if not df.empty:
            df.sort_values(by=["Session", "Room Number"], inplace=True)
            
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Invigilation Duties')
            
            worksheet = writer.sheets['Invigilation Duties']
            for i, col in enumerate(df.columns):
                column_width = max(df[col].astype(str).map(len).max(), len(col)) + 2
                worksheet.column_dimensions[chr(65 + i)].width = column_width

        buffer.seek(0)
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Invigilation_Report_{session_key}.xlsx",
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500


def format_teacher_display(teacher):
    name = (teacher.name or '').strip()
    email_user = (teacher.email or '').split('@')[0].strip()
    
    # Check if name is short initials and email has full name or vice-versa
    name_alpha = ''.join(c for c in name if c.isalpha())
    email_alpha = ''.join(c for c in email_user if c.isalpha())
    
    if len(name_alpha) <= 5 and len(email_alpha) > len(name_alpha):
        proper_name = " ".join(part.capitalize() for part in email_user.split())
        return f"{proper_name} ({name.upper()})"
    elif len(email_alpha) <= 5 and len(name_alpha) > len(email_alpha):
        return f"{name} ({email_user.upper()})"
    return name

# =====================================================================
# TEACHER PORTAL — Lookup duties by initials
# =====================================================================
@teachers_bp.route('/api/teacher/duties/<path:initials>', methods=['GET'])
def get_teacher_duties(initials):
    """Teacher Portal: look up invigilation duties by teacher initials or name."""
    try:
        query_raw = initials.strip()
        query_lower = query_raw.lower()
        clean_query = ''.join(c for c in query_lower if c.isalnum())

        # 1. Direct SQL search matching name or email
        teacher = Teacher.query.filter(
            or_(
                func.lower(Teacher.name) == query_lower,
                func.lower(Teacher.email) == query_lower,
                func.lower(Teacher.email) == f"{query_lower}@example.com",
                func.lower(Teacher.email).like(f"{query_lower}@%"),
                func.lower(Teacher.name).like(f"{query_lower}%")
            )
        ).first()

        # 2. In-memory fuzzy match across all teachers (handles initials, acronyms, dots, spaces)
        if not teacher:
            all_teachers = Teacher.query.all()
            for t in all_teachers:
                t_name = (t.name or '').strip().lower()
                t_email = (t.email or '').strip().lower()
                t_prefix = t_email.split('@')[0] if '@' in t_email else t_email

                clean_name = ''.join(c for c in t_name if c.isalnum())
                clean_prefix = ''.join(c for c in t_prefix if c.isalnum())

                if clean_query in (clean_name, clean_prefix):
                    teacher = t
                    break

                # Check acronym/initials of words (e.g. "dr saleena t s" -> "sts" or "dsts")
                words = [w for w in t_prefix.replace('.', ' ').split() if w not in ('dr', 'prof', 'mr', 'mrs', 'ms')]
                acronym = ''.join(w[0] for w in words if w)
                if clean_query and clean_query in (acronym, ''.join(w[0] for w in t_prefix.replace('.', ' ').split() if w)):
                    teacher = t
                    break

        if not teacher:
            return jsonify({
                "success": False,
                "message": "No teacher found with these initials. Please check and try again."
            }), 404

        duties = InvigilationDuty.query.options(
            db.joinedload(InvigilationDuty.room)
        ).filter_by(teacher_id=teacher.teacher_id)\
         .order_by(InvigilationDuty.session_key).all()

        display_name = format_teacher_display(teacher)

        if not duties:
            return jsonify({
                "success": True,
                "teacher_name": display_name,
                "data": [],
                "message": "No invigilation duties have been assigned yet."
            }), 200

        results = []
        for duty in duties:
            session_key = duty.session_key or ''
            date_str = ''
            session_str = ''

            if '_' in session_key:
                parts = session_key.split('_', 1)
                date_str = parts[0]  # e.g. "2026-06-08"
                raw_session = parts[1].upper()  # e.g. "MN", "FN" or "AN"
                session_str = "Morning" if raw_session in ('MN', 'FN') else "Afternoon" if raw_session in ('AN', 'AF') else raw_session
            else:
                date_str = session_key
                session_str = session_key

            room_number = duty.room.room_number if duty.room else 'N/A'

            results.append({
                "date": date_str,
                "session": session_str,
                "room_number": room_number,
                "session_key": session_key
            })

        return jsonify({
            "success": True,
            "teacher_name": display_name,
            "data": results
        }), 200

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500
