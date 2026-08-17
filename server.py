import os
import sys
import json
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
from config import config
from weather_service import weather_service
from agent import weather_agent

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

class WeatherHTTPRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/":
            self.path = "/index.html"
            return super().do_GET()

        if path == "/api/health":
            self.send_json_response({
                "status": "online",
                "model": config.MODEL_NAME,
                "version": "1.0.0"
            })
            return

        if path == "/api/weather":
            city = query.get("city", ["Karachi"])[0]
            data = weather_service.get_current_weather(city)
            self.send_json_response(data)
            return

        if path == "/api/forecast":
            city = query.get("city", ["Karachi"])[0]
            data = weather_service.get_full_forecast(city)
            self.send_json_response(data)
            return

        # Serve static assets
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/chat":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                payload = json.loads(body)
                msg = payload.get("message", "")
                result = weather_agent.chat(msg)
                self.send_json_response(result)
            except Exception as e:
                self.send_json_response({"error": str(e)}, status=500)
            return

        self.send_error(404, "Endpoint not found")

    def send_json_response(self, data: dict, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

def run_server():
    server_address = (config.HOST, config.PORT)
    httpd = HTTPServer(server_address, WeatherHTTPRequestHandler)
    print(f"✨ Qwen Weather Agent Web App running at http://{config.HOST}:{config.PORT}")
    print(f"🤖 Powered by Model: {config.MODEL_NAME}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
