import os
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = os.environ.get("VENDORHUB_SERVICE_HOST", "127.0.0.1")
PORT = 8002


class RestrictedDocumentHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/document":
            content = (
                "VendorHub Restricted Test Document\n"
                "Document ID: VH-RESTRICTED-001\n"
                "Classification: Synthetic Lab Data\n"
                "Purpose: Controlled SSRF redirect-bypass demonstration\n"
            ).encode("utf-8")

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/plain; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format_string, *args):
        print(f"[RESTRICTED TEST SERVICE] {args[0]}")


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), RestrictedDocumentHandler)

    print(f"Restricted test service listening on http://{HOST}:{PORT}")
    print("Available endpoint: /document")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nRestricted test service stopped.")
    finally:
        server.server_close()
