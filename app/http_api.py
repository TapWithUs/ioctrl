from flask import Flask, jsonify, request

from app.protocol import parse_http_mask, parse_http_state
from app.relay_controller import RelayController


def create_app(controller: RelayController) -> Flask:
    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/relays")
    def get_all_relays():
        return jsonify({"relays": controller.get_all()})

    @app.get("/relays/<int:channel>")
    def get_relay(channel: int):
        try:
            state = controller.get_state(channel)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"channel": channel, "state": state})

    @app.post("/relays/<int:channel>")
    def set_relay(channel: int):
        try:
            state = parse_http_state(request.get_json(silent=True))
            controller.set_state(channel, state)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"channel": channel, "state": state, "ok": True})

    @app.post("/relays")
    def set_all_relays():
        try:
            state = parse_http_state(request.get_json(silent=True))
            controller.set_all(state)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"ok": True, "state": state})

    @app.post("/relays/mask")
    def set_mask():
        try:
            mask = parse_http_mask(request.get_json(silent=True))
            controller.set_mask(mask)
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc)}), 400
        return jsonify({"ok": True, "mask": mask})

    return app
