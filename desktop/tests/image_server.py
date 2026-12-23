"""Serve one picture over HTTP and over HTTPS from this machine."""

import ssl
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

WIDTH = 9
PICTURE = f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{WIDTH}"/>'


class Picture(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml")
        self.send_header("Content-Length", str(len(PICTURE)))
        self.end_headers()
        self.wfile.write(PICTURE.encode())


@contextmanager
def image_server(certificate: Path | None = None) -> Iterator[str]:
    """Yield the URL of the picture; a certificate path selects HTTPS."""
    with ThreadingHTTPServer(("127.0.0.1", 0), Picture) as server:
        scheme = "http"
        if certificate is not None:
            scheme = "https"
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-subj",
                    "/CN=127.0.0.1",
                    "-keyout",
                    str(certificate),
                    "-out",
                    str(certificate.with_suffix(".crt")),
                ],
                check=True,
                capture_output=True,
            )
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(certificate.with_suffix(".crt"), certificate)
            server.socket = context.wrap_socket(server.socket, server_side=True)
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"{scheme}://127.0.0.1:{server.server_port}/picture.svg"
        finally:
            server.shutdown()
