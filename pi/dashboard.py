"""Serve the local touchscreen dashboard alongside live fusion."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread


class Dashboard:
    def __init__(self):
        self.status = (False, False, False, None)
        self.ml = None
        self.replay = None  # recording name when replaying recorded data

    def publish(self, fusion, now, alarm_id, ml=None):
        wearable = fusion.fresh(fusion.last_wearable, now)
        lidar = fusion.fresh(fusion.last_lidar, now)
        pending = fusion.pending
        waiting = (wearable and lidar and pending is not None
                   and now <= pending.t_monotonic_s + fusion.window_seconds)
        self.status = (wearable, lidar, waiting, alarm_id)
        self.ml = ml


@contextmanager
def serve_dashboard(port, audio_dir=None):
    dashboard = Dashboard()
    page = Path(__file__).with_name("dashboard.html").read_bytes()
    clips = [path.read_bytes() for path in sorted(audio_dir.glob("*.mp3"))] if audio_dir else []
    audio = {f"/alarm-audio/{i}.mp3": clip for i, clip in enumerate(clips)}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.respond("text/html; charset=utf-8", page)
            elif self.path == "/status":
                wearable, lidar, waiting, alarm_id = dashboard.status
                status = dict(wearable=wearable, lidar=lidar, waiting=waiting,
                              alarm=alarm_id, audio=list(audio))
                if dashboard.ml is not None:
                    status["ml"] = dashboard.ml
                if dashboard.replay:
                    status["replay"] = dashboard.replay
                body = json.dumps(status).encode()
                self.respond("application/json", body)
            elif self.path in audio:
                self.respond("audio/mpeg", audio[self.path])
            else:
                self.send_error(404)

        def respond(self, content_type, body):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield dashboard
        finally:
            server.shutdown()
            worker.join()
