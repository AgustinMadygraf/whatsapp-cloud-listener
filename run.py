"""
Path: run.py
"""

from src.infrastructure.flask.app import create_app
from src.infrastructure.flask.health.startup_checks import run_startup_webhook_checks
from src.infrastructure.pyngrok.tunnel import start_ngrok_tunnel_if_enabled
from src.infrastructure.settings.config import get_flask_debug, get_port, load_environment

load_environment()
FLASK_DEBUG = get_flask_debug()
PORT = get_port()
app = create_app()


if __name__ == "__main__":
    start_ngrok_tunnel_if_enabled(port=PORT, logger=app.logger)
    run_startup_webhook_checks(app)
    app.run(host="0.0.0.0", port=PORT, debug=FLASK_DEBUG)
