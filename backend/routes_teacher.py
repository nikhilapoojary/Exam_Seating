from flask import Blueprint, request, jsonify, send_file
from models import db, Teacher, Classroom, SeatingAllocation, InvigilationDuty, Exam
import pandas as pd
from collections import defaultdict
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from sqlalchemy import func

teachers_bp = Blueprint('teachers', __name__)
invigilation_bp = Blueprint('invigilation', __name__)

@teachers_bp.route('/api/teachers', methods=['GET'])
def get_teachers():
    teachers = Teacher.query.all()
    return jsonify([t.to_dict() for t in teachers]), 200

@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['DELETE'])
def delete_teacher(teacher_id):
    try:
        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return jsonify({"success": False, "error": "Teacher not found"}), 404
            
        # Optional: Clean up associated invigilation duties
        InvigilationDuty.query.filter_by(teacher_id=teacher_id).delete()
        
        db.session.delete(teacher)
        db.session.commit()
        return jsonify({"success": True, "message": "Teacher deleted successfully"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@teachers_bp.route('/api/teachers/upload', methods=['POST'])
def upload_teachers():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file part"}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "No selected file"}), 400
            
        df = pd.read_excel(file)
        
        # Determine column names (case-insensitive)
        cols = {c.lower().strip(): c for c in df.columns}
        
        name_col = cols.get('name', cols.get('teacher name'))
        init_col = cols.get('init')
        email_col = cols.get('email', cols.get('email id'))
        
        if not name_col:
            return jsonify({"success": False, "error": "Excel must contain a 'NAME' column"}), 400
            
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
            existing = Teacher.query.filter_by(email=email).first()
            if not existing:
                teacher = Teacher(
                    name=name,
                    email=email,
                    password='password123' # Default password
                )
                db.session.add(teacher)
                added_count += 1
                
        db.session.commit()
        return jsonify({"success": True, "message": f"{added_count} teachers uploaded successfully!"})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@invigilation_bp.route('/api/invigilation/allocate', methods=['POST'])
def allocate_invigilation():
    try:
        data = request.json or {}
        mode = data.get('mode', 'single') # 'all' or 'single'
        session_key = data.get('session_key')
        
        if mode == 'single' and not session_key:
            return jsonify({"success": False, "error": "Session key required for single mode"}), 400
            
        # 1. Determine which rooms are used
        used_rooms = set()
        
        if mode == 'all':
            # Global mode: find rooms used by any allocation
            allocs = SeatingAllocation.query.all()
            for a in allocs:
                if a.seat and a.seat.room_id:
                    used_rooms.add(a.seat.room_id)
            if not used_rooms:
                return jsonify({"success": False, "error": "No rooms are currently allocated for exams."}), 400
                
            # Find all unique sessions
            exams = Exam.query.all()
            target_sessions = set(f"{e.date.strftime('%Y-%m-%d')}_{e.session}" for e in exams if e.date and e.session)
            if not target_sessions:
                return jsonify({"success": False, "error": "No exams scheduled."}), 400

                
        else:
            # Single mode: find rooms used in this specific session
            date_str, session_str = session_key.split('_')
            exams_in_session = Exam.query.filter_by(date=date_str, session=session_str).all()
            exam_ids = [e.id for e in exams_in_session]
            if not exam_ids:
                return jsonify({"success": False, "error": "No exams found for this session"}), 400
                
            allocs = SeatingAllocation.query.filter(SeatingAllocation.exam_id.in_(exam_ids)).all()
            for a in allocs:
                if a.seat and a.seat.room_id:
                    used_rooms.add(a.seat.room_id)
            target_sessions = {session_key}
            
        if not used_rooms:
            return jsonify({"success": False, "error": "No rooms are currently allocated for exams."}), 400
            
        # 2. Delete existing duties for target sessions
        for s_key in target_sessions:
            InvigilationDuty.query.filter_by(session_key=s_key).delete()
        
        # Also delete any old 'GLOBAL' duties to prevent duplicates
        if mode == 'all':
            InvigilationDuty.query.filter_by(session_key='GLOBAL').delete()
        
        # 3. Get all teachers and their current total duty counts
        teachers = Teacher.query.all()
        if not teachers:
            return jsonify({"success": False, "error": "No teachers available. Please upload teachers first."}), 400
            
        # Count existing duties per teacher across ALL sessions to ensure global fairness
        duty_counts = {t.teacher_id: 0 for t in teachers}
        all_duties = InvigilationDuty.query.all()
        for d in all_duties:
            if d.teacher_id in duty_counts:
                duty_counts[d.teacher_id] += 1
                
        # 4. Assign one teacher per used room for each target session
        allocations = []
        used_rooms_list = list(used_rooms)
        
        for s_key in target_sessions:
            for room_id in used_rooms_list:
                # Pick teacher with minimum duties
                best_teacher_id = min(duty_counts, key=duty_counts.get)
                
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
        return jsonify({"success": False, "error": str(e)}), 500

@invigilation_bp.route('/api/invigilation', methods=['GET'])
def get_invigilation():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        if session_key == 'GLOBAL':
            duties = InvigilationDuty.query.order_by(InvigilationDuty.session_key, InvigilationDuty.room_id).all()
        else:
            duties = InvigilationDuty.query.filter_by(session_key=session_key).all()
        return jsonify([d.to_dict() for d in duties]), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@invigilation_bp.route('/api/invigilation/<int:duty_id>', methods=['PUT'])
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
        return jsonify({"success": False, "error": str(e)}), 500

@invigilation_bp.route('/api/invigilation/session/<session_key>', methods=['DELETE'])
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
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500



@invigilation_bp.route('/api/reports/invigilation/pdf', methods=['GET'])
def download_invigilation_pdf():
    try:
        session_key = request.args.get('session_key', 'GLOBAL')
        if session_key == 'GLOBAL':
            duties = InvigilationDuty.query.order_by(InvigilationDuty.session_key, InvigilationDuty.room_id).all()
        else:
            duties = InvigilationDuty.query.filter_by(session_key=session_key).all()
        
        if not duties:
            return jsonify({"success": False, "error": "No invigilation duties found for this session."}), 404
            
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        elements = []
        
        styles = getSampleStyleSheet()
        title_style = styles['Heading1']
        title_style.alignment = 1 # Center
        
        title_text = f"Invigilation Duty Report - {session_key.replace('_', ' ')}" if session_key != 'GLOBAL' else "Invigilation Duty Report - All Sessions"
        elements.append(Paragraph(title_text, title_style))
        elements.append(Spacer(1, 20))
        
        # Group duties by session
        from collections import defaultdict
        grouped_duties = defaultdict(list)
        for d in duties:
            s_key = d.session_key or 'Unknown'
            grouped_duties[s_key].append(d)
            
        for s_key in sorted(grouped_duties.keys()):
            if session_key == 'GLOBAL':
                elements.append(Paragraph(f"<b>Session: {s_key.replace('_', ' ')}</b>", styles['Heading3']))
                elements.append(Spacer(1, 10))
                
            data = [['Sl No', 'Room Number', 'Teacher Name']]
            
            session_duties = sorted(grouped_duties[s_key], key=lambda d: d.room.room_number if d.room else '')
            for idx, duty in enumerate(session_duties):
                room_no = duty.room.room_number if duty.room else 'N/A'
                teacher_name = duty.teacher.name if duty.teacher else 'N/A'
                data.append([str(idx + 1), room_no, teacher_name])
                
            table = Table(data, colWidths=[50, 150, 300])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ALIGN', (1, 1), (-1, -1), 'LEFT'),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -1), 'CENTER'),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 20))
            
        doc.build(elements)
        
        buffer.seek(0)
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Invigilation_Report_{session_key}.pdf",
            mimetype='application/pdf'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# =====================================================================
# TEACHER PORTAL — Lookup duties by initials
# =====================================================================
@teachers_bp.route('/api/teacher/duties/<initials>', methods=['GET'])
def get_teacher_duties(initials):
    """Teacher Portal: look up invigilation duties by teacher initials."""
    try:
        # Initials are stored as the email prefix (e.g. "abc@example.com" → initials = "abc")
        search_email = f"{initials.strip().lower()}@example.com"
        teacher = Teacher.query.filter(func.lower(Teacher.email) == search_email).first()

        if not teacher:
            return jsonify({
                "success": False,
                "message": "No teacher found with these initials. Please check and try again."
            }), 404

        duties = InvigilationDuty.query.filter_by(teacher_id=teacher.teacher_id)\
            .order_by(InvigilationDuty.session_key).all()

        if not duties:
            return jsonify({
                "success": True,
                "teacher_name": teacher.name,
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
                raw_session = parts[1]  # e.g. "MN" or "AN"
                session_str = "Morning" if raw_session == 'MN' else "Afternoon" if raw_session == 'AN' else raw_session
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
            "teacher_name": teacher.name,
            "data": results
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
