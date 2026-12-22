from flask import Blueprint, request, jsonify 

students_bp = Blueprint('student', __name__)
slist=['Ann','Ben','Cat','Dan'] 

@students_bp.route('', methods=['GET'])          # prefix supplies /api/v1/student
def list_students():
    return {'data': slist},200

@students_bp.route('/<int:id>', methods=['GET'])
def get_student(id: int):
    if not 0<id<=len(slist):
        return {'message':'Student doesn\'t exist'}, 400
    return {'message':slist[id-1]},200

@students_bp.route("", methods=["POST"])
def create_student():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Valid JSON is required"}), 400
    if "name" not in data:
        return jsonify({"error":"Name required"}), 400
    if not data["name"]:
        return jsonify({"error":"Valid name required"}), 400
    slist.append(data["name"])
    return jsonify({"message":f"ID: {len(slist)}"}), 201