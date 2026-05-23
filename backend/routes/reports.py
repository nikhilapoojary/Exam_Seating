from flask import Blueprint, send_file, jsonify
from db import db
from models.seating_allocation import SeatingAllocation
from models.exam import Exam
from models.seat import Seat
from models.classroom import Classroom
import io
import xlsxwriter
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

reports_bp = Blueprint('reports', __name__)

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
        exam        = Exam.query.get(exam_id)
        allocations = SeatingAllocation.query.filter_by(exam_id=exam_id).all()

        if not allocations:
            return jsonify({"success": False, "error": "No allocation found"}), 404

        output = io.BytesIO()
        doc    = SimpleDocTemplate(output, pagesize=A4)
        styles = getSampleStyleSheet()
        story  = []

        story.append(Paragraph(f"Seating Arrangement — {exam.subject}", styles['Title']))
        story.append(Paragraph(
            f"Date: {exam.date}  |  Sem: {exam.sem}  |  Branch: {exam.branch}",
            styles['Normal']
        ))
        story.append(Spacer(1, 20))

        table_data = [['#', 'USN', 'Student Name', 'Branch', 'Room', 'Bench', 'Seat']]
        for i, a in enumerate(allocations):
            table_data.append([
                str(i + 1),
                a.usn,
                a.student.name if a.student else '',
                a.student.branch if a.student else '',
                f"Room {a.seat.room_id}" if a.seat else '',
                str(a.seat.bench_number) if a.seat else '',
                f"Seat {a.seat.seat_position}" if a.seat else ''
            ])

        t = Table(table_data, colWidths=[25, 80, 120, 60, 50, 50, 50])
        t.setStyle(TableStyle([
            ('BACKGROUND',     (0, 0), (-1, 0),  colors.HexColor('#003366')),
            ('TEXTCOLOR',      (0, 0), (-1, 0),  colors.white),
            ('FONTNAME',       (0, 0), (-1, 0),  'Helvetica-Bold'),
            ('FONTSIZE',       (0, 0), (-1, 0),  10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4ff')]),
            ('GRID',           (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE',       (0, 1), (-1, -1), 9),
        ]))

        story.append(t)
        story.append(Spacer(1, 20))
        story.append(Paragraph(
            f"Total students allocated: {len(allocations)}",
            styles['Normal']
        ))

        doc.build(story)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"seating_{exam.subject}_{exam.date}.pdf"
        )

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500