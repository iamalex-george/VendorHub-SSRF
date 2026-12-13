import os
from http.server import BaseHTTPRequestHandler, HTTPServer


HOST = os.environ.get("VENDORHUB_SERVICE_HOST", "127.0.0.1")
PORT = 8001
RESTRICTED_HOST = os.environ.get(
    "VENDORHUB_RESTRICTED_HOST", "127.0.0.1"
)


class DocumentHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/document":
            content = (
                "VendorHub Controlled Test Document\n"
                "Document ID: VH-TEST-001\n"
                "Classification: Synthetic Lab Data\n"
                "Purpose: SSRF retrieval validation\n"
            ).encode("utf-8")

            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", f"http://{RESTRICTED_HOST}:8002/document")
            self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format_string, *args):
        print(f"[TEST SERVICE] {args[0]}")


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), DocumentHandler)

    print(f"Controlled test service listening on http://{HOST}:{PORT}")
    print("Available endpoint: /document")
    print("Redirect test endpoint: /redirect")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nTest service stopped.")
    finally:
        server.server_close()
