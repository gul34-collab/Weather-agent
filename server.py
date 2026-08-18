import os
import sys
from flask import Flask, request, jsonify, send_from_directory
from config import config
from weather_service import weather_service
from agent import weather_agent

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Initialize Flask app
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")

# Enable CORS helper
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

@app.route("/", methods=["GET"])
def index():
    # Prefer root index.html if present, else static/index.html
    root_index = os.path.join(BASE_DIR, "index.html")
    if os.path.exists(root_index):
        return send_from_directory(BASE_DIR, "index.html")
    return send_from_directory(STATIC_DIR, "index.html")

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "online",
        "model": config.MODEL_NAME,
        "runtime": "Vercel / CPython Serverless WSGI",
        "version": "1.0.0"
    })

@app.route("/api/weather", methods=["GET"])
def get_weather():
    city = request.args.get("city", "Karachi")
    data = weather_service.get_current_weather(city)
    return jsonify(data)

@app.route("/api/forecast", methods=["GET"])
def get_forecast():
    city = request.args.get("city", "Karachi")
    data = weather_service.get_full_forecast(city)
    return jsonify(data)

@app.route("/api/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return "", 200

    payload = request.get_json(silent=True) or {}
    user_msg = payload.get("message", "")
    current_city = payload.get("current_city")
    if not user_msg:
        return jsonify({"reply": "Please provide a query.", "location": None, "weather": None}), 400

    try:
        res = weather_agent.chat(user_msg, current_selected_city=current_city)
        return jsonify(res)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Vercel entrypoint alias
handler = app

if __name__ == "__main__":
    print(f"✨ Qwen Weather Agent running on http://{config.HOST}:{config.PORT}")
    print(f"🤖 Powered by Model: {config.MODEL_NAME}")
    app.run(host=config.HOST, port=config.PORT, debug=True)
