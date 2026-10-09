from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from extensions import limiter
from models import db
import os
import logging

logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = Flask(__name__)
app.config.from_object(Config)

limiter.init_app(app)

CORS(app, resources={
    r"/*": {
        "origins": [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://automaticseatingarrangement.netlify.app",
            "https://automaticexamseating.netlify.app"
        ],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }
})

db.init_app(app)

with app.app_context():
    db.create_all()

from routes import (
    students_bp,
    classrooms_bp,
    exams_bp,
    allocation_bp,
    reports_bp
)

from routes_teacher import (
    teachers_bp,
    invigilation_bp
)

from routes_auth import auth_bp

app.register_blueprint(students_bp)
app.register_blueprint(classrooms_bp)
app.register_blueprint(exams_bp)
app.register_blueprint(allocation_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(teachers_bp)
app.register_blueprint(invigilation_bp)
app.register_blueprint(auth_bp)


@app.route('/health', methods=['GET'])
def health():
    return {"status": "Backend is running"}, 200


@app.route('/api/test')
def test():
    try:
        db.session.execute(db.text('SELECT 1'))
        return jsonify({
            "message": "DB connected successfully!"
        }), 200

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


if __name__ == '__main__':
    # Default to False for production safety unless explicitly enabled
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() in (
        'true',
        '1',
        't'
    )

    app.run(
        debug=debug_mode,
        port=5000
    )