from flask import jsonify, request
 
def register_routes(app):
    @app.route('/')
    def index():
        return {'message': 'Hello route'} 

    @app.route("/get", methods=["GET"])
    def hello():
        return jsonify({"message": "Hello, Jane Doe!"}), 200

    @app.route("/post", methods=["POST"])
    def post_data():
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Valid JSON is required"}), 400
        if "name" not in data:
            return jsonify({"error":"Please provide name"}), 400
        name = data.get("name")
        if not name:
            return jsonify({"error": "Name is required"}), 400
        return jsonify({"message": "Data received successfully","name": name}), 201
    
