from flask import Blueprint, request, jsonify
from models import db, Admin, Teacher, TeacherLogin
from auth_utils import verify_password, hash_password, login_required, admin_required
import jwt
import datetime
from flask import current_app

auth_bp = Blueprint('auth', __name__)


def generate_token(user_id, role):
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')


@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        role = data.get('role', '')  # 'admin' or 'teacher'

        if not username or not password or role not in ('admin', 'teacher'):
            return jsonify({"success": False, "error": "Username, password, and role are required"}), 400

        if role == 'admin':
            user = Admin.query.filter_by(username=username).first()
            if not user or not verify_password(password, user.password_hash):
                return jsonify({"success": False, "error": "Invalid credentials"}), 401
            token = generate_token(user.admin_id, 'admin')
            return jsonify({"success": True, "token": token, "role": "admin", "name": user.username}), 200

        else:  # teacher
            user = TeacherLogin.query.filter_by(username=username).first()
            if not user or not verify_password(password, user.password_hash):
                return jsonify({"success": False, "error": "Invalid credentials"}), 401
            token = generate_token(user.id, 'teacher')
            return jsonify({"success": True, "token": token, "role": "teacher", "name": "Teacher"}), 200

    except Exception as e:
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@auth_bp.route('/api/auth/change-password', methods=['PUT'])
@login_required
def change_password():
    try:
        data = request.get_json()
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')

        if not old_password or not new_password:
            return jsonify({"success": False, "error": "Old and new password are required"}), 400

        if len(new_password) < 8:
            return jsonify({"success": False, "error": "New password must be at least 8 characters"}), 400

        role = request.user_role
        user_id = request.user_id

        if role == 'admin':
            user = Admin.query.get(user_id)
        else:
            user = TeacherLogin.query.get(user_id)

        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404

        if not verify_password(old_password, user.password_hash):
            return jsonify({"success": False, "error": "Current password is incorrect"}), 401

        user.password_hash = hash_password(new_password)
        db.session.commit()

        return jsonify({"success": True, "message": "Password changed successfully"}), 200

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@auth_bp.route('/api/auth/register', methods=['POST'])
def register_admin():
    try:
        data = request.get_json()
        fullname = data.get('fullname', '').strip()
        email = data.get('email', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not fullname or not email or not username or not password:
            return jsonify({"success": False, "error": "All fields are required"}), 400

        if len(password) < 8:
            return jsonify({"success": False, "error": "Password must be at least 8 characters"}), 400

        # Check if username or email already exists
        if Admin.query.filter_by(username=username).first():
            return jsonify({"success": False, "error": "Username already exists"}), 400
            
        if Admin.query.filter_by(email=email).first():
            return jsonify({"success": False, "error": "Email already exists"}), 400

        # Create new admin
        new_admin = Admin()
        new_admin.fullname = fullname
        new_admin.email = email
        new_admin.username = username
        new_admin.password_hash = hash_password(password)
        db.session.add(new_admin)
        db.session.commit()

        # Log them in automatically
        token = generate_token(new_admin.admin_id, 'admin')
        return jsonify({"success": True, "message": "Admin registered successfully", "token": token, "role": "admin", "name": new_admin.username}), 201

    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error registering admin: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@auth_bp.route('/api/auth/admin/profile', methods=['GET', 'PUT'])
@admin_required
def admin_profile():
    admin = Admin.query.get(request.user_id)
    if not admin:
        return jsonify({"success": False, "error": "Admin not found"}), 404
        
    if request.method == 'GET':
        return jsonify({
            "success": True, 
            "profile": {
                "fullname": admin.fullname,
                "email": admin.email,
                "username": admin.username
            }
        })
        
    # PUT request
    try:
        data = request.get_json()
        if 'fullname' in data:
            admin.fullname = data['fullname']
        if 'email' in data:
            # Check if email is used by another admin
            existing = Admin.query.filter(Admin.email == data['email'], Admin.admin_id != admin.admin_id).first()
            if existing:
                return jsonify({"success": False, "error": "Email already in use"}), 400
            admin.email = data['email']
        if 'password' in data and data['password']:
            if len(data['password']) < 8:
                return jsonify({"success": False, "error": "Password must be at least 8 characters"}), 400
            admin.password_hash = hash_password(data['password'])
            
        db.session.commit()
        return jsonify({"success": True, "message": "Profile updated successfully"})
    except Exception as e:
        db.session.rollback()
        import logging
        logging.error(f"Error updating admin profile: {str(e)}", exc_info=True)
        return jsonify({"success": False, "error": "An internal server error occurred"}), 500

@auth_bp.route('/api/auth/teacher-logins', methods=['GET'])
@admin_required
def get_teacher_logins():
    from models import TeacherLogin
    logins = TeacherLogin.query.all()
    return jsonify([t.to_dict() for t in logins]), 200

@auth_bp.route('/api/auth/teacher-logins', methods=['POST'])
@admin_required
def add_teacher_login():
    from models import TeacherLogin
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')

        if not username or not password:
            return jsonify({"success": False, "error": "Username and password are required"}), 400

        if TeacherLogin.query.filter_by(username=username).first():
            return jsonify({"success": False, "error": "Username already exists"}), 400

        new_login = TeacherLogin(username=username, password_hash=hash_password(password))
        db.session.add(new_login)
        db.session.commit()
        return jsonify({"success": True, "message": "Teacher login added successfully"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to add teacher login"}), 500

@auth_bp.route('/api/auth/teacher-logins/<int:id>', methods=['PUT'])
@admin_required
def update_teacher_login(id):
    from models import TeacherLogin
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')

        login_acc = TeacherLogin.query.get(id)
        if not login_acc:
            return jsonify({"success": False, "error": "Teacher login not found"}), 404

        if username:
            existing = TeacherLogin.query.filter(TeacherLogin.username == username, TeacherLogin.id != id).first()
            if existing:
                return jsonify({"success": False, "error": "Username already in use"}), 400
            login_acc.username = username
        
        if password:
            if len(password) < 6:
                return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400
            login_acc.password_hash = hash_password(password)

        db.session.commit()
        return jsonify({"success": True, "message": "Teacher login updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to update teacher login"}), 500

@auth_bp.route('/api/auth/teacher-logins/<int:id>', methods=['DELETE'])
@admin_required
def delete_teacher_login(id):
    from models import TeacherLogin
    try:
        login_acc = TeacherLogin.query.get(id)
        if not login_acc:
            return jsonify({"success": False, "error": "Teacher login not found"}), 404

        db.session.delete(login_acc)
        db.session.commit()
        return jsonify({"success": True, "message": "Teacher login deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to delete teacher login"}), 500
