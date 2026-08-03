from flask import Blueprint, request, jsonify
from models import db, Admin, Teacher
from auth_utils import verify_password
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