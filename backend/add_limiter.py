import os

def add_limiter(filepath, function_names):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    # We also need to add `from extensions import limiter` at the top
    if 'from extensions import limiter' not in content:
        content = content.replace("from file_validation import is_valid_excel_file", "from file_validation import is_valid_excel_file\nfrom extensions import limiter")
    
    lines = content.split("\n")
    new_lines = []
    
    # Look for @route above the functions
    for i, line in enumerate(lines):
        new_lines.append(line)
        # Identify the route line before the target functions
        if "@" in line and ".route" in line and "upload" in line:
            new_lines.append(f"@limiter.limit('5 per minute')")
            
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(new_lines))

add_limiter("routes.py", ["upload_students", "upload_classrooms", "upload_timetable"])
add_limiter("routes_teacher.py", ["upload_teachers"])
