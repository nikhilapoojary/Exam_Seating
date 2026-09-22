import os
import re

def refactor_errors(directory):
    for filename in os.listdir(directory):
        if filename.endswith(".py") and filename not in ["refactor_errors.py", "app.py"]:
            filepath = os.path.join(directory, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            
            # We want to find: return jsonify({"success": False, "error": str(e)}), 500
            # and replace with logging and generic error.
            # But the exact string varies.
            
            # Regex to match: return jsonify({..."error": str(e)...}), 500
            # Or similar. Let's just find "str(e)" in a jsonify call inside an except block.
            # Let's do a simpler regex: 
            # replace '"error": str(e)' with '"error": "An internal server error occurred"'
            # wait, we also want to add logging.
            # Let's replace:
            # except Exception as e:
            #     db.session.rollback() (optional)
            #     return jsonify(...)
            
            new_content = []
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if '"error": str(e)' in line or "'error': str(e)" in line or '"error":str(e)' in line:
                    # Let's grab the leading whitespace
                    indent = len(line) - len(line.lstrip())
                    spaces = " " * indent
                    new_content.append(f'{spaces}import logging')
                    new_content.append(f'{spaces}logging.error(f"Error: {{str(e)}}", exc_info=True)')
                    line = line.replace('str(e)', '"An internal server error occurred"')
                new_content.append(line)
                
            with open(filepath, "w", encoding="utf-8") as f:
                f.write('\n'.join(new_content))

if __name__ == "__main__":
    refactor_errors(".")
