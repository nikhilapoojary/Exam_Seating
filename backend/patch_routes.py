import re

def patch_routes():
    with open('c:/Exam_Seating/backend/routes.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Add joinedload import if not present
    if 'from sqlalchemy.orm import joinedload' not in content:
        content = content.replace('from sqlalchemy.exc import IntegrityError', 'from sqlalchemy.exc import IntegrityError\nfrom sqlalchemy.orm import joinedload')

    # Find SeatingAllocation.query and add options
    # We look for .all() that follows SeatingAllocation.query
    # Since regex can be tricky with newlines, let's replace specific patterns
    pattern1 = r"(allocations\s*=\s*SeatingAllocation\.query.*?(?:\.filter|\.order_by)[^\)]+\)\s*)\.all\(\)"
    
    # Actually, we can just replace .all() with .options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam)).all() for those specific queries.
    
    # A safer way: replace .join(Exam, SeatingAllocation.exam_id == Exam.id)\
    # with .join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\
    
    content = content.replace(
        ".join(Exam, SeatingAllocation.exam_id == Exam.id)\\",
        ".join(Exam, SeatingAllocation.exam_id == Exam.id).options(joinedload(SeatingAllocation.student), joinedload(SeatingAllocation.seat).joinedload(Seat.classroom), joinedload(SeatingAllocation.exam))\\"
    )

    with open('c:/Exam_Seating/backend/routes.py', 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("Patched routes.py successfully.")

if __name__ == '__main__':
    patch_routes()
