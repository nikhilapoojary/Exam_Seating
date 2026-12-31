import bcrypt
from functools import wraps
from flask import request, jsonify, current_app, g
import jwt

def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode('utf-8'), salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def _decode_request_token():
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None, (jsonify({"success": False, "error": "Missing or invalid authorization token"}), 401)

    parts = auth_header.split(' ', 1)
    token = parts[1].strip() if len(parts) == 2 else ''
    if not token:
        return None, (jsonify({"success": False, "error": "Missing authorization token"}), 401)

    try:
        payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None, (jsonify({"success": False, "error": "Session expired, please log in again"}), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify({"success": False, "error": "Invalid token"}), 401)

    if 'user_id' not in payload or 'role' not in payload:
        return None, (jsonify({"success": False, "error": "Malformed token payload"}), 401)

    return payload, None

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        payload, err = _decode_request_token()
        if err:
            return err
        g.user_id = payload['user_id']
        g.user_role = payload['role']
        request.user_id = payload['user_id']    # kept for backward compatibility
        request.user_role = payload['role']     # with existing route code
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        payload, err = _decode_request_token()
        if err:
            return err
        if payload['role'] != 'admin':
            return jsonify({"success": False, "error": "Admin access required"}), 403
        g.user_id = payload['user_id']
        g.user_role = payload['role']
        request.user_id = payload['user_id']
        request.user_role = payload['role']
        return f(*args, **kwargs)
    return decorated