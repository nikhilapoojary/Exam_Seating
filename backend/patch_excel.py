import re

file_path = r'c:\Exam_Seating\backend\routes.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

start_idx = content.find('def generate_excel_workbook(date_str, session, allocations, global_mode=False):')
end_idx = content.find('@reports_bp.route', start_idx)

old_func = content[start_idx:end_idx]

new_func = """def generate_excel_workbook(date_str, session, allocations, global_mode=False):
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
                            text_val = f"{a.usn}\\n{subj_text}" if subj_text else f"{a.usn}"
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

"""

content = content.replace(old_func, new_func)
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Patched!")
