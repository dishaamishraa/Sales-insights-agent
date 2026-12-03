from flask import Flask, request, jsonify
from flask_cors import CORS
from agent import ask

app = Flask(__name__)
CORS(app)

@app.post("/api/ask")
def api_ask():
    q = (request.get_json(silent=True) or {}).get("question", "").strip()
    if not q:
        return jsonify(error="Please enter a question."), 400
    try:
        return jsonify(ask(q))
    except Exception as e:
        return jsonify(error=f"Agent failed: {e}"), 500

if __name__ == "__main__":
    app.run(port=5000, debug=True)
