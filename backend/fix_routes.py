import re
with open('routes.py', 'r') as f:
    content = f.read()

new_func = '''@students_bp.route('/api/students/upload', methods=['POST'])
@limiter.limit('5 per minute')
@admin_required
def upload_students():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400
            
        file = request.files['file']
        
        is_valid, error_msg = is_valid_excel_file(file)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400

        branch = request.form.get('branch')
        sem = request.form.get('sem')

        if not branch or not sem:
            return jsonify({"success": False, "error": "Branch and semester are required"}), 400
            
        try:
            sem = int(sem)
        except ValueError:
            return jsonify({"success": False, "error": "Semester must be a number"}), 400

        try:
            df = pd.read_excel(file)
        except Exception as e:
            return jsonify({"success": False, "error": f"Failed to read Excel file: {str(e)}"}), 400
            
        if len(df.columns) < 2:
            return jsonify({"success": False, "error": "Excel file must contain at least two columns for USN and Name"}), 400

        cols = df.columns.astype(str).str.lower().str.strip().tolist()
        df.columns = cols
        
        usn_col = None
        name_col = None
        
        for c in cols:
            if not usn_col and any(k in c for k in ['usn', 'reg', 'roll', 'id']):
                usn_col = c
            elif not name_col and any(k in c for k in ['name', 'student']):
                name_col = c
                
        if not usn_col or not name_col:
            return jsonify({"success": False, "error": "Missing column: Could not detect 'usn' and 'name' columns in the uploaded file."}), 400

        df.rename(columns={usn_col: 'usn', name_col: 'name'}, inplace=True)

        inserted_count = 0
        skipped_count = 0
        
        # MySQL unique constraints are case-insensitive by default.
        existing_usns = {s.usn.upper() for s in Student.query.all()}

        for _, row in df.iterrows():
            if pd.isna(row['usn']) or pd.isna(row['name']):
                continue
                
            usn = str(row['usn']).strip()
            name = str(row['name']).strip()
            
            if not usn or str(usn).lower() == 'nan':
                continue
                
            if usn.upper() in existing_usns:
                skipped_count += 1
                continue
                
            new_student = Student(
                usn=usn,
                name=name,
                sem=sem,
                branch=branch
            )
            db.session.add(new_student)
            existing_usns.add(usn.upper())
            inserted_count += 1

        db.session.commit()
        
        return jsonify({
            "success": True,
            "inserted": inserted_count,
            "skipped": skipped_count
        })

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error in upload_students: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": f"An internal server error occurred: {str(e)}"}), 500
'''

content = re.sub(
    r'@students_bp\.route\(\'/api/students/upload\'.*?def upload_students\(\):.*?return jsonify\(\{"success": False, "error": "An internal server error occurred"\}\), 500', 
    new_func, 
    content, 
    flags=re.DOTALL
)

with open('routes.py', 'w') as f:
    f.write(content)
print('Replaced upload_students successfully.')
