from flask import Flask
from flask_cors import CORS

from citywalk_app.routes import bp


def create_app():
    app = Flask(__name__)
    CORS(app, resources={
        r"/plan_route": {"origins": "*"},
        r"/chat_route": {"origins": "*"},
        r"/profile": {"origins": "*"},
    }, supports_credentials=True)
    app.register_blueprint(bp)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
