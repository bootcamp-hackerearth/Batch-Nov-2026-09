from flask import Blueprint, jsonify

students_bp = Blueprint(
    "students",
    __name__,
    url_prefix="/api/students"
)

students = [
    {"id": 1, "name": "Ziko"},
    {"id": 2, "name": "Niko"},
    {"id": 3, "name": "Shawn"},
    {"id": 4, "name": "Sara"}
]


@students_bp.route("/", methods=["GET"])
def get_students():
    return jsonify(students), 200


@students_bp.route("/<int:student_id>", methods=["GET"])
def get_student(student_id):
    for student in students:
        if student["id"] == student_id:
            return jsonify(student), 200

    return jsonify({"error": "Student not found"}), 404