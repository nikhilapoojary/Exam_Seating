import os
import re

def fix_backend():
    file_path = 'c:\\Exam_Seating\\backend\\routes.py'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Add ParagraphStyle to top
    if 'from reportlab.lib.styles import ParagraphStyle' not in content[:500]:
        content = content.replace('from reportlab.lib.pagesizes import A4, landscape',
                                  'from reportlab.lib.pagesizes import A4, landscape\\nfrom reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet')

    # 2. Extract Excel Workbook Logic
    # We will replace download_session_excel with a helper + endpoint
    
    target_excel = """@reports_bp.route('/api/reports/session/excel', methods=['GET'])
def download_session_excel():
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
                            text_val = f"{a.usn}\\n{a.exam.subject}"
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
                            text_val = f"{a.usn}\\n{a.exam.subject}"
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
                            text_val = f"{a.usn}\\n{a.exam.subject}"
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
        )"""

    replacement_excel = """def generate_excel_workbook(date_str, session, allocations, global_mode=False):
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
                        text_val = f"{a.usn}\\n{subj_text}"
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
                        text_val = f"{a.usn}\\n{subj_text}"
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
                        text_val = f"{a.usn}\\n{subj_text}"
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

        allocations = SeatingAllocation.query\\
            .join(Exam, SeatingAllocation.exam_id == Exam.id)\\
            .filter(Exam.date == date_val, Exam.session == session)\\
            .all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocations found for this session."}), 404

        output = generate_excel_workbook(date_str, session, allocations, global_mode=False)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"seating_{date_str}_{session}.xlsx"
        )"""
    content = content.replace(target_excel, replacement_excel)

    # 3. Add /api/reports/all_sessions/excel
    all_sessions_excel = """
@reports_bp.route('/api/reports/all_sessions/excel', methods=['GET'])
def download_all_sessions_excel():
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

        output = generate_excel_workbook("All Days", "Global", allocations, global_mode=True)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=f"global_seating_arrangement.xlsx"
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
"""
    # Insert it right before @reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])
    insert_point = "@reports_bp.route('/api/reports/all_sessions/pdf', methods=['GET'])"
    content = content.replace(insert_point, all_sessions_excel + "\\n" + insert_point)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    fix_backend()
