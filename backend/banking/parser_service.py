"""Private Unix-socket endpoint. Runs without Django, credentials or network."""
from http.client import HTTPConnection
from pathlib import Path
import os
import socket
import subprocess
import sys

SOCKET = "/run/parser/worker.sock"
MAX_OUTPUT = 350100


class LocalConnection(HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(SOCKET)


def isolated(fmt, body):
    connection = LocalConnection("localhost", timeout=24)
    try:
        connection.request("POST", "/" + fmt, body)
        response = connection.getresponse()
        data = response.read(MAX_OUTPUT + 1)
        if response.status != 200 or len(data) > MAX_OUTPUT:
            raise ValueError
        return data
    finally:
        connection.close()


def parse(fmt, body):
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {"SYSTEMROOT", "PATH", "TEMP", "TMP", "WINDIR"}}
    result = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).with_name("worker.py")), fmt],
        input=body, timeout=20, env={**env, "OPENBLAS_NUM_THREADS": "1"},
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
    )
    if len(result.stdout) > MAX_OUTPUT:
        raise ValueError
    return result.stdout


def application(environ, start_response):
    try:
        fmt = environ["PATH_INFO"][1:]
        size = int(environ["CONTENT_LENGTH"])
        if (environ["REQUEST_METHOD"] != "POST" or fmt not in ("pdf", "csv", "xlsx")
                or not 0 < size <= (2 << 20) + 4096):
            raise ValueError
        output = parse(fmt, environ["wsgi.input"].read(size))
    except Exception:
        start_response("400 Bad Request", [])
        return [b""]
    start_response("200 OK", [("Content-Type", "application/json")])
    return [output]

