import os
import re

def patch_delete_errors():
    routes_files = ['backend/routes.py', 'backend/routes_teacher.py']
    
    for filepath in routes_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Add import if missing
        if 'from sqlalchemy.exc import IntegrityError' not in content:
            content = "from sqlalchemy.exc import IntegrityError\n" + content
            
        # We need to find delete functions and modify their except blocks.
        # We can find the function definitions: def delete_...
        # and then the first 'except Exception as e:' after it, and insert 'except IntegrityError as e:' before it.
        
        lines = content.split('\n')
        new_lines = []
        in_delete_func = False
        
        for i, line in enumerate(lines):
            if line.strip().startswith('def delete_'):
                in_delete_func = True
            
            if in_delete_func and 'except Exception as e:' in line:
                indent = line[:len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}except IntegrityError as e:")
                new_lines.append(f"{indent}    db.session.rollback()")
                new_lines.append(f"{indent}    import logging")
                new_lines.append(f"{indent}    logging.error(f\"IntegrityError: {{str(e)}}\", exc_info=True)")
                new_lines.append(f"{indent}    return jsonify({{\"success\": False, \"error\": \"Cannot delete this record because it is referenced elsewhere (e.g., seats, allocations, or duties). Please delete related records first.\"}}), 400")
                in_delete_func = False # Only patch the first one in the function
                
            new_lines.append(line)
            
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines))
            
    print("Patch applied.")

if __name__ == '__main__':
    patch_delete_errors()
