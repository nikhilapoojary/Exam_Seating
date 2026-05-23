from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from db import db                    # ← must be this

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)
db.init_app(app)                     # ← must be init_app, not SQLAlchemy(app)

from models.student            import Student
from models.teacher            import Teacher
from models.classroom          import Classroom
from models.exam               import Exam
from models.seat               import Seat
from models.seating_allocation import SeatingAllocation

from routes.students   import students_bp
from routes.classrooms import classrooms_bp
from routes.exams      import exams_bp
from routes.allocation import allocation_bp
from routes.reports    import reports_bp

app.register_blueprint(students_bp)
app.register_blueprint(classrooms_bp)
app.register_blueprint(exams_bp)
app.register_blueprint(allocation_bp)
app.register_blueprint(reports_bp)

@app.route('/api/test')
def test():
    try:
        db.session.execute(db.text('SELECT 1'))
        return jsonify({"message": "DB connected successfully!"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)