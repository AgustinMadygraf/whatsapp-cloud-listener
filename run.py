from src.infrastructure.flask.app import create_app
from src.infrastructure.settings.config import get_flask_debug, get_port

FLASK_DEBUG = get_flask_debug()
PORT = get_port()
app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=FLASK_DEBUG)
