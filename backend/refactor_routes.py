import re

def refactor_routes():
    with open('c:\\Exam_Seating\\backend\\routes.py', 'r') as f:
        content = f.read()

    # We need to insert the `append_session_pdf_story` and `add_pdf_footer` functions before `@reports_bp.route('/api/reports/session/pdf', methods=['GET'])`
    # Also add the new endpoints.
    
    # Let's find the start of the `download_session_pdf`
    search_str = "@reports_bp.route('/api/reports/session/pdf', methods=['GET'])"
    idx = content.find(search_str)
    
    if idx == -1:
        print("Could not find download_session_pdf")
        return

    # Extract the logic inside download_session_pdf to use as a template, or just inject our predefined functions
    
    helper_functions = """
def append_session_pdf_story(date_str, session, allocations, story, styles):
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
        story.append(PageBreak())

def add_pdf_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    today = datetime.now().strftime('%Y-%m-%d')
    canvas.drawCentredString(doc.pagesize[0] / 2.0, 15, f"Generated on: {today}")
    canvas.restoreState()

"""

    new_download_session_pdf = """@reports_bp.route('/api/reports/session/pdf', methods=['GET'])
def download_session_pdf():
    try:
        date_str = request.args.get('date')
        session = request.args.get('session')

        if not date_str or not session:
            return jsonify({"success": False, "error": "date and session are required"}), 400

        date_val = datetime.strptime(date_str, '%Y-%m-%d').date()

        allocations = SeatingAllocation.query\\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\\
            .filter(Exam.date == date_val, Exam.session == session)\\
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
"""

    new_endpoints = """
@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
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
        return jsonify({"success": False, "error": str(e)}), 500

@allocation_bp.route('/api/allocation/all_sessions', methods=['GET'])
def get_all_sessions():
    try:
        allocated_exams = db.session.query(Exam.date, Exam.session).join(SeatingAllocation).distinct().all()
        
        data = []
        for d, s in allocated_exams:
            data.append({
                'date': d.strftime('%Y-%m-%d'),
                'session': s or 'MN',
                'key': f"{d.strftime('%Y-%m-%d')}_{s or 'MN'}"
            })
            
        # Sort by date descending, then session
        data.sort(key=lambda x: (x['date'], x['session']), reverse=True)
        
        return jsonify({
            "success": True,
            "data": data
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
            
            def get_next_largest_group():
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
                active_branches[p] = get_next_largest_group()

            for bench in block:
                for p in range(len(bench)):
                    seat = bench[p]
                    
                    if active_branches[p] is not None and len(students_by_group[active_branches[p]]) == 0:
                        active_branches[p] = get_next_largest_group()
                        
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
"""

    end_idx = content.find("@students_bp.route('/api/student/seating/<usn>', methods=['GET'])")
    
    # We replace from download_session_pdf down to end_idx
    new_content = content[:idx] + helper_functions + new_download_session_pdf + new_endpoints + "\\n" + content[end_idx:]
    
    with open('c:\\Exam_Seating\\backend\\routes.py', 'w') as f:
        f.write(new_content)
        
if __name__ == '__main__':
    refactor_routes()
