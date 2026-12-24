from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/")
def home():
    return "Hello, World!"


@app.route("/api/message", methods=["GET"])
def get_message():
    return jsonify({"message": "Hello from GET"})


@app.route("/api/message", methods=["POST"])
def post_message():
    data = request.get_json()

    if not data or "name" not in data:
        return jsonify({"error": "Name is required"}), 400

    return jsonify({"received": data}), 200