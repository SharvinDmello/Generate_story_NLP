
from flask import Flask, render_template, request, jsonify
import os
from pipeline import Pipeline

app = Flask(__name__, static_folder="static", template_folder="templates")


pipeline = Pipeline(memory_path="memory.json")

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/reset", methods=["POST"])
def reset_memory():
    try:
        default = {"characters": {}, "events": []}
        pipeline.write_memory(default)
        return jsonify({"ok": True, "message": "Memory reset successful."})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.json or {}
    prompt = data.get("prompt", "").strip()
    user_action = data.get("user_action", None)
    if not prompt:
        return jsonify({"error": "Empty prompt"}), 400


    try:

        result = pipeline.process_and_generate(prompt)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":

    app.run(host="0.0.0.0", port=5000, debug=True)
