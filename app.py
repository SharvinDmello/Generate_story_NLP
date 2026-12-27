import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from generators import GenerationError
from pipeline import Pipeline

load_dotenv()
MAX_PROMPT_CHARS = 8000


def create_app(pipeline=None):
    app = Flask(__name__)
    pipeline = pipeline or Pipeline()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/engines")
    def engines():
        return jsonify({name: {"label": engine.label, **engine.status()}
                        for name, engine in pipeline.engines.items()})

    @app.post("/api/reset")
    def reset_memory():
        pipeline.reset_memory()
        return jsonify({"ok": True})

    @app.post("/api/generate")
    def generate():
        data = request.get_json(silent=True)
        data = data if isinstance(data, dict) else {}
        prompt = data.get("prompt")
        model = data.get("model") or None
        engine = data.get("engine", "local")
        if not isinstance(prompt, str) or not prompt.strip():
            return jsonify({"error": "Please enter a story prompt."}), 400
        if len(prompt) > MAX_PROMPT_CHARS:
            return jsonify({"error": f"Prompt is over {MAX_PROMPT_CHARS} characters."}), 400
        if not isinstance(engine, str) or not isinstance(model, (str, type(None))):
            return jsonify({"error": "Invalid engine or model."}), 400
        try:
            return jsonify(pipeline.process_and_generate(prompt, engine, model))
        except GenerationError as e:
            return jsonify({"error": str(e)}), 502

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Server error. See the terminal for details."}), 500

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
