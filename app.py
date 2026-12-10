"""Flask entry point for the Group 47 recycling coordinator."""

import os
import secrets
from pathlib import Path

from flask import Flask, jsonify, render_template, request, session

from batches import BatchStore, RuleError
from conversation import confirmation, execute, reply
from interpretation import OllamaInterpreter, interpret_demo


def create_app(config=None):
    """Build the Flask app with an overridable interpreter and data file."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32),
        INTERPRETER=os.environ.get("INTERPRETER", "ollama"),
        OLLAMA_URL=os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"),
        OLLAMA_MODEL=os.environ.get("OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M"),
        BATCH_DATA_FILE=os.environ.get("BATCH_DATA_FILE", str(Path(__file__).parent / "data" / "records.json")),
        OLLAMA_TIMEOUT=float(os.environ.get("OLLAMA_TIMEOUT", "30")),
        MAX_CONTENT_LENGTH=8192,
    )
    if config:
        app.config.update(config)
    mode = app.config["INTERPRETER"]
    if mode not in {"ollama", "demo"}:
        raise ValueError("INTERPRETER must be ollama or demo.")
    store = BatchStore(app.config["BATCH_DATA_FILE"])
    ollama = OllamaInterpreter(app.config["OLLAMA_URL"], app.config["OLLAMA_MODEL"], app.config["OLLAMA_TIMEOUT"])

    @app.get("/")
    def index():
        return render_template("index.html", interpreter=mode)

    @app.get("/records")
    def records():
        try:
            snapshot = store.overview()
            return jsonify(batches=list(snapshot["batches"].values()), output_lots=list(snapshot["output_lots"].values()))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            app.logger.exception("Records could not be read")
            return jsonify(reply("failed", "Records are temporarily unavailable.")), 503

    @app.post("/chat")
    def chat():
        body = request.get_json(silent=True)
        message = body.get("message") if isinstance(body, dict) else None
        if not isinstance(message, str) or not message.strip() or len(message) > 1000:
            return jsonify(reply("failed", "Enter a message between 1 and 1,000 characters.")), 400
        message = message.strip()
        state = dict(session.get("dialogue", {}))
        interpretation = "session"
        try:
            # Confirmation acts on an existing proposal, so it never goes to the model.
            result = confirmation(message, state, store)
            if result is None:
                # A new request supersedes an unanswered confirmation prompt.
                state.pop("pending", None)
                if mode == "demo":
                    interpretation = "demo"
                    action = interpret_demo(message)
                else:
                    try:
                        interpretation = "ollama"
                        action = ollama(message)
                    except RuntimeError:
                        app.logger.warning("Ollama unavailable or returned an invalid request. Using the demo interpreter.")
                        interpretation = "fallback"
                        action = interpret_demo(message)
                result = execute(message, action, state, store)
        except RuleError as exc:
            result = reply("failed", str(exc))
        except (OSError, ValueError, TypeError, KeyError):
            app.logger.exception("Chat operation failed")
            result = reply("failed", "The request could not be completed. Please try again.")
        session["dialogue"] = state
        return jsonify(**result, interpreter=interpretation)

    # The chat UI reads every response as JSON, so errors must be JSON too.
    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(reply("failed", "The request is too large. Enter a message of at most 1,000 characters.")), 413

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(reply("failed", "Not found.")), 404

    @app.errorhandler(405)
    def wrong_method(_error):
        return jsonify(reply("failed", "Method not allowed.")), 405

    @app.errorhandler(500)
    def server_error(_error):
        return jsonify(reply("failed", "The request could not be completed. Nothing was reported as done.")), 500

    return app


if __name__ == "__main__":
    create_app().run(port=int(os.environ.get("PORT", "5179")))
