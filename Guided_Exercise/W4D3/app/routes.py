from flask import Blueprint, jsonify, request

students_bp = Blueprint(
    "students",
    __name__,
    url_prefix="/api/students"
)

students = [
    {"id": 1, "name": "Ziko", "age": 22, "course": "Python"},
    {"id": 2, "name": "Niko", "age": 23, "course": "Java"},
    {"id": 3, "name": "Shawn", "age": 21, "course": "Flask"},
    {"id": 4, "name": "Sara", "age": 22, "course": "React"}
]


def validate_student(data):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"

    if not data.get("name") or not isinstance(data.get("name"), str):
        return "Valid name is required"

    if not isinstance(data.get("age"), int) or isinstance(data.get("age"), bool) or data["age"] <= 0:
        return "Valid positive age is required"

    if not data.get("course") or not isinstance(data.get("course"), str):
        return "Valid course is required"

    return None


@students_bp.route("/", methods=["GET"])
def get_students():
    return jsonify(students), 200


@students_bp.route("/<int:student_id>", methods=["GET"])
def get_student(student_id):
    student = next((s for s in students if s["id"] == student_id), None)

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    return jsonify(student), 200


@students_bp.route("/", methods=["POST"])
def create_student():
    data = request.get_json(silent=True)
    error = validate_student(data)

    if error:
        return jsonify({"error": error}), 400

    new_id = max((s["id"] for s in students), default=0) + 1

    student = {
        "id": new_id,
        "name": data["name"],
        "age": data["age"],
        "course": data["course"]
    }

    students.append(student)

    return jsonify(student), 201


@students_bp.route("/<int:student_id>", methods=["PUT"])
def update_student(student_id):
    student = next((s for s in students if s["id"] == student_id), None)

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    data = request.get_json(silent=True)
    error = validate_student(data)

    if error:
        return jsonify({"error": error}), 400

    student["name"] = data["name"]
    student["age"] = data["age"]
    student["course"] = data["course"]

    return jsonify(student), 200


@students_bp.route("/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    student = next((s for s in students if s["id"] == student_id), None)

    if student is None:
        return jsonify({"error": "Student not found"}), 404

    students.remove(student)

    return jsonify({"message": "Student deleted successfully"}), 200