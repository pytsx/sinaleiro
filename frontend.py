"""Serve os arquivos do painel e encaminha chamadas REST à API por HTTP."""
import http.client
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

WEB = Path(__file__).with_name("web")
# Em duas máquinas, ENGINE_URL aponta para o endereço privado da VM da API.
ENGINE = urlsplit(os.environ.get("ENGINE_URL", "http://127.0.0.1:8001"))
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


class Frontend(BaseHTTPRequestHandler):
    """Trata arquivos estáticos e pedidos de API recebidos do navegador."""

    def reply(self, status, data, content_type, location=None):
        """Escreve uma resposta HTTP com tamanho explícito e sem cache do estado."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(data)

    def proxy(self):
        """Repassa método, rota e corpo à API, preservando seu status e cabeçalho Location."""
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        if not 0 <= size <= 4096:
            return self.reply(413, b'{"erro":"Corpo fora do limite."}', "application/json")
        data = self.rfile.read(size) if size else None
        # A fronteira entre os processos é HTTP. O motor recebe o mesmo método, caminho e corpo.
        connection_class = http.client.HTTPSConnection if ENGINE.scheme == "https" else http.client.HTTPConnection
        upstream = connection_class(ENGINE.netloc, timeout=3)
        try:
            upstream.request(self.command, self.path, data, {"Content-Type": "application/json"})
            response = upstream.getresponse()
            status, body, location = response.status, response.read(), response.getheader("Location")
        except (OSError, http.client.HTTPException):
            status, body, location = 502, json.dumps({"erro": "Motor da simulação indisponível."}).encode(), None
        finally:
            upstream.close()
        self.reply(status, body, "application/json; charset=utf-8", location)

    def dispatch(self):
        """Roteia /api ao motor e entrega os três recursos estáticos do navegador."""
        path = urlsplit(self.path).path
        try:
            # O navegador acessa um único endereço para carregar a página e consultar a API.
            if path.startswith("/api/"):
                return self.proxy()
            if self.command == "GET" and path in ASSETS:
                name, content_type = ASSETS[path]
                return self.reply(200, (WEB / name).read_bytes(), content_type + "; charset=utf-8")
            self.reply(404, b"", "text/plain")
        except (BrokenPipeError, ConnectionResetError):
            pass

    do_GET = do_POST = do_PUT = do_DELETE = dispatch

    def log_request(self, code="-", size="-"):
        if not (self.command == "GET" and self.path == "/api/semaforos" and str(code) == "200"):
            super().log_request(code, size)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    # Na nuvem, um proxy HTTPS pode encaminhar usuários a várias interfaces como esta.
    # Compartilhar uma API permite atender mais espectadores preservando um único relógio por ID.
    with ThreadingHTTPServer((host, port), Frontend) as server:
        print(f"Interface em http://{host}:{port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

