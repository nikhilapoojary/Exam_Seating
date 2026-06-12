import os
import re

def refactor_backend():
    file_path = 'c:\\Exam_Seating\\backend\\routes.py'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update append_session_pdf_story to take global_mode
    target_pdf_helper = """def append_session_pdf_story(date_str, session, allocations, story, styles):"""
    replacement_pdf_helper = """def append_session_pdf_story(date_str, session, allocations, story, styles, global_mode=False):"""
    content = content.replace(target_pdf_helper, replacement_pdf_helper)

    target_subject1 = """room_exams = {a.exam.subject for a in room_allocations[classroom.room_id] if a.exam}"""
    replacement_subject1 = """if global_mode:
            room_exams = {f"{a.student.branch} Sem {a.student.sem}" for a in room_allocations[classroom.room_id] if a.student}
        else:
            room_exams = {a.exam.subject for a in room_allocations[classroom.room_id] if a.exam}"""
    content = content.replace(target_subject1, replacement_subject1)

    target_subject2 = """display_text = f"<b>{a.usn}</b><br/>{a.exam.subject}" """
    replacement_subject2 = """subj_text = f"{a.student.branch} Sem {a.student.sem}" if global_mode else a.exam.subject
                            display_text = f"<b>{a.usn}</b><br/>{subj_text}" """
    # target_subject2 appears 3 times in the code (for Left, Middle, Right)
    content = content.replace(target_subject2, replacement_subject2)

    # 2. Update download_all_sessions_pdf
    target_all_pdf = """@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
def download_all_sessions_pdf():
    try:
        # Get all distinct date and sessions that have allocations
        allocated_exams = db.session.query(Exam.date, Exam.session).join(SeatingAllocation).distinct().all()
        if not allocated_exams:
            return jsonify({"success": False, "error": "No allocations found in the system."}), 404
            
        # Sort by date, then session
        allocated_exams.sort(key=lambda x: (x[0], x[1] or 'MN'))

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

        for exam_date, session in allocated_exams:
            date_str = exam_date.strftime('%Y-%m-%d')
            allocations = SeatingAllocation.query\\
                .join(Exam, SeatingAllocation.exam_id == Exam.id)\\
                .filter(Exam.date == exam_date, Exam.session == session)\\
                .all()
            if allocations:
                append_session_pdf_story(date_str, session, allocations, story, styles)

        doc.build(story, onFirstPage=add_pdf_footer, onLaterPages=add_pdf_footer)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"seating_all_sessions.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500"""
        
    replacement_all_pdf = """@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
def download_all_sessions_pdf():
    try:
        from sqlalchemy import func
        subquery = db.session.query(
            SeatingAllocation.usn,
            func.min(SeatingAllocation.allocation_id).label('min_id')
        ).group_by(SeatingAllocation.usn).subquery()
        
        allocations = SeatingAllocation.query.join(
            subquery, 
            db.and_(
                SeatingAllocation.usn == subquery.c.usn,
                SeatingAllocation.allocation_id == subquery.c.min_id
            )
        ).all()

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
        return jsonify({"success": False, "error": str(e)}), 500"""
    content = content.replace(target_all_pdf, replacement_all_pdf)

    # 3. Add get_global_pattern endpoint
    global_pattern_endpoint = """
@allocation_bp.route('/api/allocation/global_pattern', methods=['GET'])
def get_global_pattern():
    try:
        from sqlalchemy import func
        subquery = db.session.query(
            SeatingAllocation.usn,
            func.min(SeatingAllocation.allocation_id).label('min_id')
        ).group_by(SeatingAllocation.usn).subquery()
        
        allocations = SeatingAllocation.query.join(
            subquery, 
            db.and_(
                SeatingAllocation.usn == subquery.c.usn,
                SeatingAllocation.allocation_id == subquery.c.min_id
            )
        ).all()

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
"""
    # Insert it right before @allocation_bp.route('/api/allocation/generate_all', methods=['POST'])
    insert_point = "@allocation_bp.route('/api/allocation/generate_all', methods=['POST'])"
    content = content.replace(insert_point, global_pattern_endpoint + "\\n" + insert_point)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    refactor_backend()
