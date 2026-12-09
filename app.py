"""Local traffic monitor, served on the loopback interface."""

import argparse
import json
import logging
import mimetypes
import threading
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from flask import Flask, jsonify, request
from waitress import create_server

from monitor import Monitor
from storage import Conflict, Store
from zones import DEFAULT_ZONES, validate_zones

ROOT = Path(__file__).resolve().parent


def create_app(monitor):
    # Windows registry associations can label .js files as plain text.
    mimetypes.add_type("text/javascript", ".js")
    app = Flask(__name__, static_folder=str(ROOT / "static"))
    app.config.update(MAX_CONTENT_LENGTH=64 * 1024, TRUSTED_HOSTS=["127.0.0.1", "localhost"])

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        return jsonify(application="its-lane-monitor", status=monitor.state["status"])

    @app.get("/api/state")
    def state():
        return jsonify(monitor.snapshot())

    @app.get("/stream.mjpg")
    def stream():
        return app.response_class(monitor.frames(),
                                  content_type="multipart/x-mixed-replace; boundary=frame")

    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.put("/api/zones")
    def zones():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("revision")) is not int:
            return jsonify(error="Укажите версию редактируемой разметки."), 400
        try:
            monitor.configure(data["revision"], validate_zones(data.get("zones")))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except Conflict as exc:
            return jsonify(error=str(exc)), 409
        return state()

    @app.post("/api/playback")
    def playback():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or type(data.get("paused")) is not bool:
            return jsonify(error="Требуется значение paused типа boolean."), 400
        monitor.pause(data["paused"])
        return state()

    return app


def main():
    parser = argparse.ArgumentParser(description="Поток — мониторинг дорожного движения")
    parser.add_argument("--video", type=Path, default=ROOT / "assets" / "4.asf")
    parser.add_argument("--model", type=Path, default=ROOT / "assets" / "detector")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--browser", action="store_true", help="Открыть страницу мониторинга")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Допустимый диапазон портов 1–65535")
    url = f"http://127.0.0.1:{args.port}"
    if args.browser:
        try:
            with urlopen(url + "/api/health", timeout=1) as response:
                running = json.load(response).get("application") == "its-lane-monitor"
            if running:
                webbrowser.open(url)
                return
        except (URLError, ValueError, OSError):
            pass
    initial = DEFAULT_ZONES if args.video.resolve() == (ROOT / "assets" / "4.asf").resolve() else []
    store = Store(args.data_dir / "traffic.sqlite3", initial_zones=validate_zones(initial))
    monitor = Monitor(args.video, args.model, store)
    app = create_app(monitor)
    try:
        server = create_server(app, host="127.0.0.1", port=args.port, threads=16)
    except OSError as exc:
        parser.exit(1, f"Не удалось открыть {url}. Выберите другой порт через --port. {exc}\n")
    print(f"Поток   {url}\nБаза данных   {store.path}\nДля остановки нажмите Ctrl+C.", flush=True)
    monitor.thread.start()
    if args.browser:
        threading.Timer(.3, webbrowser.open, args=(url,)).start()
    try:
        server.run()
    finally:
        monitor.stop()
        server.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    main()
