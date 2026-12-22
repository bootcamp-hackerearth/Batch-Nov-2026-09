from flask import Flask, request, jsonify
from flask_cors import CORS
import re

app = Flask(__name__)

# Enable CORS for frontend running on localhost:5001
CORS(app, resources={
    r"/*": {"origins": "http://localhost:5001"}
})

# In-memory student list
students = [
    {"id": 1, "name": "Arun", "age": 21, "email": "arun@gmail.com"},
    {"id": 2, "name": "Meera", "age": 22, "email": "meera@gmail.com"}
]

# Generate unique IDs
next_id = 3


# -------------------------------
# VALIDATION FUNCTION
# -------------------------------

def validate_student(data):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"

    required_fields = ["name", "age", "email"]

    for field in required_fields:
        if field not in data:
            return f"{field} is required"

    if not isinstance(data["name"], str) or not data["name"].strip():
        return "Name must be a non-empty string"

    if type(data["age"]) is not int or data["age"] <= 0:
        return "Age must be a positive integer"

    if not isinstance(data["email"], str):
        return "Email must be a string"

    email_pattern = r"^[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}$"

    if not re.match(email_pattern, data["email"].strip()):
        return "Invalid email format"

    return None


# -------------------------------
# CREATE STUDENT - POST
# -------------------------------

@app.route("/students", methods=["POST"])
def create_student():
    global next_id

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"error": "Request must contain valid JSON"}), 400

    error = validate_student(data)

    if error:
        return jsonify({"error": error}), 400

    # Check duplicate email
    for student in students:
        if student["email"].lower() == data["email"].strip().lower():
            return jsonify({"error": "Email already exists"}), 409

    new_student = {
        "id": next_id,
        "name": data["name"].strip(),
        "age": data["age"],
        "email": data["email"].strip()
    }

    students.append(new_student)
    next_id += 1

    return jsonify({
        "message": "Student created successfully",
        "student": new_student
    }), 201


# -------------------------------
# READ ALL STUDENTS - GET
# -------------------------------

@app.route("/students", methods=["GET"])
def get_students():
    return jsonify({
        "message": "Students retrieved successfully",
        "students": students
    }), 200


# -------------------------------
# READ SINGLE STUDENT - GET
# -------------------------------

@app.route("/students/<int:student_id>", methods=["GET"])
def get_student(student_id):
    for student in students:
        if student["id"] == student_id:
            return jsonify(student), 200

    return jsonify({"error": "Student not found"}), 404


# -------------------------------
# UPDATE STUDENT - PUT
# -------------------------------

@app.route("/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"error": "Request must contain valid JSON"}), 400

    error = validate_student(data)

    if error:
        return jsonify({"error": error}), 400

    for student in students:
        if student["id"] == student_id:

            # Check duplicate email excluding current student
            for existing in students:
                if (existing["id"] != student_id and
                    existing["email"].lower() == data["email"].strip().lower()):
                    return jsonify({"error": "Email already exists"}), 409

            student["name"] = data["name"].strip()
            student["age"] = data["age"]
            student["email"] = data["email"].strip()

            return jsonify({
                "message": "Student updated successfully",
                "student": student
            }), 200

    return jsonify({"error": "Student not found"}), 404


# -------------------------------
# DELETE STUDENT - DELETE
# -------------------------------

@app.route("/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):

    for student in students:
        if student["id"] == student_id:
            students.remove(student)

            return jsonify({
                "message": "Student deleted successfully"
            }), 200

    return jsonify({"error": "Student not found"}), 404


# -------------------------------
# JSON ERROR HANDLERS
# -------------------------------

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "Resource not found"
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        "error": "HTTP method not allowed"
    }), 405


@app.errorhandler(400)
def bad_request(error):
    return jsonify({
        "error": "Bad request"
    }), 400


@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({
        "error": "Internal server error"
    }), 500


# -------------------------------
# RUN APPLICATION
# -------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=5000)