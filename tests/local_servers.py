"""A small venue site and a stand-in for Groq, so tests need no key or internet."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VENUES = {
    1: [
        dict(name="Lotus Banquets", hall="Pearl", location="Andheri East, Mumbai",
             price="Rs. 850 per plate", capacity="150-1200", rating=4.7, reviews="1,204"),
        dict(name="Lotus Banquets", hall="Ruby", location="Andheri East, Mumbai",
             price="Rs. 950 per plate", capacity="80-450", rating=4.7, reviews=88),
        dict(name="Café Marigold", hall="", location="Bandra West, Mumbai",
             price="₹1,400 per plate", capacity="Upto 120", rating=None, reviews=None),
    ],
    2: [dict(name="Harbour House", hall="", location="Colaba, Mumbai",
             price="", capacity="50-300", rating=4.2, reviews=12)],
}


def listing(number):
    cards = "".join(
        f"<article><h2>{v['name']}</h2><h3>{v['hall']}</h3><p>{v['location']}</p>"
        f"<p>{v['price']}</p><p>{v['capacity']} guests</p></article>"
        for v in VENUES[number]
    )
    return f"<html><body><nav>Menu</nav><h1>Venues</h1>{cards}</body></html>"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body, kind="text/html; charset=utf-8"):
        body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/robots.txt":
            self.reply(200, "User-agent: *\nDisallow: /private/\n", "text/plain")
        elif self.path.startswith("/stuck"):  # ignores the page number, like VenueLook
            self.reply(200, listing(1))
        elif self.path in ("/venues", "/private/venues"):
            self.reply(200, listing(1))
        elif self.path in ("/venues?page=2", "/venues/page/2/"):
            self.reply(200, listing(2))
        else:
            self.reply(404, "<html><body>Not found</body></html>")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(body)
        if self.headers["Authorization"] != "Bearer good-key":
            error = {"error": {"message": "Invalid API Key", "type": "invalid_request_error"}}
            return self.reply(401, json.dumps(error), "application/json")
        if self.server.refuse_next:
            self.server.refuse_next -= 1
            error = {"error": {"message": "Rate limit reached", "type": "tokens"}}
            return self.reply(429, json.dumps(error), "application/json")
        prompt = body["messages"][0]["content"]
        found = [v for page in VENUES.values() for v in page
                 if v["name"] in prompt and v["hall"] in prompt]
        found.append(dict(name="Venue Name 1", location="Location 1", price="Price 1"))
        self.reply(200, json.dumps({
            "id": "1", "object": "chat.completion", "created": 1, "model": body["model"],
            "service_tier": "on_demand",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": f"<blocks>{json.dumps(found)}</blocks>"}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
        }), "application/json")


def start():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.requests = []
    server.refuse_next = 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"
