
from reporting import create_app

# Create the Flask application.
app = create_app()


if __name__ == "__main__":
    # Start the reporting application on port 5002.
    app.run(host="127.0.0.1", port=5002, debug=True)
