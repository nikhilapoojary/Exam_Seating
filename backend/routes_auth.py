from flask import Blueprint, request, jsonify
from models import db, Admin, Teacher
from auth_utils import verify_password, hash_password, login_required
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
            user = Teacher.query.filter_by(email=username).first()
            if not user or not verify_password(password, user.password_hash):
                return jsonify({"success": False, "error": "Invalid credentials"}), 401
            token = generate_token(user.teacher_id, 'teacher')
            return jsonify({"success": True, "token": token, "role": "teacher", "name": user.name}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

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
            user = Teacher.query.get(user_id)

        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404

        if not verify_password(old_password, user.password_hash):
            return jsonify({"success": False, "error": "Current password is incorrect"}), 401

        user.password_hash = hash_password(new_password)
        db.session.commit()

        return jsonify({"success": True, "message": "Password changed successfully"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500