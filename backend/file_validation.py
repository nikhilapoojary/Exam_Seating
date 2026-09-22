import werkzeug.utils

def is_valid_excel_file(file):
    """
    Validates an uploaded file for security:
    1. Checks if it has a valid extension.
    2. Uses secure_filename.
    3. Checks magic bytes to verify it's an actual ZIP/XLSX file.
    """
    if not file or not file.filename:
        return False, "No file selected"
        
    filename = werkzeug.utils.secure_filename(file.filename)
    if not filename.endswith('.xlsx'):
        return False, "Only .xlsx files are allowed"
        
    try:
        # Check magic bytes for ZIP/XLSX (PK..)
        header = file.read(4)
        file.seek(0) # Reset file pointer for pandas to read
        if header != b'PK\x03\x04':
            return False, "Invalid file content. Must be a valid Excel file."
    except Exception as e:
        return False, "Error reading file content"
        
    return True, filename
