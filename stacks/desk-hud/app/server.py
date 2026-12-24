"""Desk HUD: serves the 3D page and the few live facts it needs.

Standard library only. Anyone in the tailnet can look; only OWNER_LOGIN can see and switch the plugs.
"""
from __future__ import annotations

import gzip
import hashlib
import ipaddress
import json
import mimetypes
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.request
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import sdcp
import shape

STATIC = Path(__file__).parent / "static"
PORT = int(os.getenv("PORT", "8095"))
GLANCES = os.getenv("GLANCES_URL", "http://127.0.0.1:61208").rstrip("/")
TAPO = os.getenv("TAPO_URL", "http://127.0.0.1:8096").rstrip("/")
OWNER = os.getenv("OWNER_LOGIN", "").strip().lower()
OCTOPRINT = {"http": int(os.getenv("OCTOPRINT_PORT", "5000")),
             "https": int(os.getenv("OCTOPRINT_TAILNET_PORT", "10000"))}
OCTOPRINT_KEY = Path(os.getenv("OCTOPRINT_KEY_FILE", "/run/octoprint.secrets"))
HOMEPAGE = {"http": int(os.getenv("HOMEPAGE_PORT", "3000")),
            "https": int(os.getenv("HOMEPAGE_TAILNET_PORT", "3443"))}
CENTAURI_IP = os.getenv("CENTAURI_IP", "")
CENTAURI_PORT = int(os.getenv("CENTAURI_PORT", "80"))
CENTAURI_DIR = Path(os.getenv("CENTAURI_COMPOSE_DIR", "/centauri"))
GCODE_DIR = Path(os.getenv("GCODE_DIR", "/gcode"))  # copies of what the slicer sent, see elegoo-connect/tee.py
LAN = ipaddress.ip_network(os.getenv("LAN_SUBNET", "192.168.1.0/24"))
IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


def port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.8):
            return True
    except OSError:
        return False


def is_own_address(ip: str) -> bool:
    """You can only bind to an address that belongs to this machine."""
    try:
        with socket.socket() as s:
            s.bind((ip, 0))
        return True
    except OSError:
        return False


def centauri_ip() -> str:
    """The printer's address changes, so read the one update-printer-ip.sh last wrote."""
    for file in sorted([*CENTAURI_DIR.glob("*.yml"), *CENTAURI_DIR.glob("*.yaml")]):
        try:
            text = file.read_text(errors="ignore")
        except OSError:
            continue
        for line in text.splitlines():
            for ip in IPV4.findall(line.split("#", 1)[0]):
                try:
                    on_lan = ipaddress.ip_address(ip) in LAN
                except ValueError:
                    continue
                if on_lan and ip != str(LAN.network_address) and not is_own_address(ip):
                    return ip
    return CENTAURI_IP


def octoprint(name: str, key: str) -> Any:
    request = urllib.request.Request(f"http://127.0.0.1:{OCTOPRINT['http']}/api/{name}", headers={"X-Api-Key": key})
    with urllib.request.urlopen(request, timeout=3) as r:
        return json.load(r)


@lru_cache(maxsize=32)
def print_height(path: str, _date: Any, key: str) -> float | None:
    """How tall the object is, in mm, from OctoPrint's own analysis of the file."""
    facts = octoprint(f"files/local/{quote(path)}", key).get("gcodeAnalysis") or {}
    return (facts.get("dimensions") or {}).get("height")


MAX_FILE = 300_000_000
_shapes: dict[str, tuple[str, str, int]] = {}  # printer -> id, address and size of its current file


def remember(printer: str, url: str, size: int, version: str) -> str:
    """A name for this version of the file. Only the current job of each printer can be asked for."""
    name = hashlib.sha256(f"{printer}|{version}".encode()).hexdigest()[:24]
    _shapes[printer] = (name, url, size)
    return name


def ender_shape(file: dict[str, Any]) -> str | None:
    path, size = file.get("path"), file.get("size")
    if not path or not size or file.get("origin") != "local" or size > MAX_FILE:
        return None
    return remember("ender", f"http://127.0.0.1:{OCTOPRINT['http']}/downloads/files/local/{quote(path)}", size,
                    f"{path}|{size}|{file.get('date')}")


@lru_cache(maxsize=8)
def centauri_file(ip: str, path: str, _task: str, _minute: int) -> tuple[int, str] | None:
    """Asked at most once a minute: the printer answers 500 "device busy" while it prints.
    None: it doesn't hand this file out (it may be on a USB stick)."""
    try:
        return sdcp.file_facts(ip, path)
    except (urllib.error.HTTPError, ValueError):
        return None


def centauri_copy(path: str) -> str | None:
    """The copy kept when the slicer sent the file through this server."""
    copy = GCODE_DIR / path.rsplit("/", 1)[-1]
    try:
        facts = copy.stat()
    except (OSError, ValueError):
        return None
    if not copy.is_file() or not 0 < facts.st_size <= MAX_FILE:
        return None
    return remember("centauri", copy.as_uri(), facts.st_size, f"{path}|{facts.st_size}|{facts.st_mtime_ns}")


def centauri_shape(ip: str, path: str, task: str) -> str | None:
    if not path:
        return None
    if name := centauri_copy(path):
        return name
    try:
        facts = centauri_file(ip, path, task, int(time.monotonic() // 60))
    except OSError:  # no answer this time; ask again on the next round
        return None
    if not facts or not 0 < facts[0] <= MAX_FILE:
        return None
    return remember("centauri", sdcp.file_url(ip, path), facts[0], f"{path}|{facts[0]}|{facts[1]}|{task}")


@lru_cache(maxsize=2)
def object_shape(name: str) -> bytes:
    printer, url, size = next((p, url, size) for p, (n, url, size) in _shapes.copy().items() if n == name)
    centauri = printer == "centauri"
    headers = {} if centauri else {"X-Api-Key": OCTOPRINT_KEY.read_text().strip()}  # the key is for OctoPrint only
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return gzip.compress(shape.read(r, size, (256.0, 256.0) if centauri else (220.0, 220.0), by_layer=centauri), 5)


def ender_job() -> dict[str, Any]:
    """What the Ender is doing. The key is read each time, so changing it needs no restart."""
    try:
        key = OCTOPRINT_KEY.read_text().strip()
    except OSError:
        key = ""
    if not key:
        return {"error": "no-key"}
    try:
        data = octoprint("job", key)
    except urllib.error.HTTPError as e:
        return {"error": "key" if e.code in (401, 403) else "octoprint"}
    except (OSError, ValueError):
        return {"error": "octoprint"}
    try:
        heat = octoprint("printer?exclude=sd", key)
    except (OSError, ValueError):  # OctoPrint answers 409 while the printer isn't connected
        heat = {}
    flags = (heat.get("state") or {}).get("flags") or {}
    temps = heat.get("temperature") or {}
    height = None
    file, progress = (data.get("job") or {}).get("file") or {}, data.get("progress") or {}
    if file.get("path") and file.get("origin") == "local":
        try:
            height = print_height(file["path"], file.get("date"), key)
        except (OSError, ValueError):  # printing from the SD card, or deleted since
            pass
    return {"connected": bool(flags.get("operational")), "height": height, "shape": ender_shape(file),
            "busy": any(flags.get(f) for f in ("printing", "pausing", "paused", "resuming", "cancelling", "finishing")),
            "paused": bool(flags.get("paused") or flags.get("pausing")),
            "file": file.get("display") or file.get("name"),
            "percent": progress.get("completion"), "left": progress.get("printTimeLeft"),
            "nozzle": (temps.get("tool0") or {}).get("actual"), "bed": (temps.get("bed") or {}).get("actual")}


def centauri_job(ip: str) -> dict[str, Any]:
    try:
        job = sdcp.job(ip)
        path, task = job.pop("path"), job.pop("task")
        return {**job, "shape": centauri_shape(ip, path, task) if job["busy"] or job["finished"] else None}
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return {"error": "printer"}


def printers() -> dict[str, Any]:
    ip = centauri_ip()
    centauri_up = bool(ip) and port_open(ip, CENTAURI_PORT)
    port = "" if CENTAURI_PORT == 80 else f":{CENTAURI_PORT}"
    return {
        "ender": {"up": port_open("127.0.0.1", OCTOPRINT["http"]), "ports": OCTOPRINT, "job": ender_job()},
        "centauri": {"up": centauri_up, "job": centauri_job(ip) if centauri_up else None,
                     "url": f"http://{ip}{port}/" if ip else None},
        "homepage": {"up": port_open("127.0.0.1", HOMEPAGE["http"]), "ports": HOMEPAGE},
    }


def glances(name: str) -> Any:
    """Glances 4 first, then the older version 3 address."""
    for version in (4, 3):
        try:
            with urllib.request.urlopen(f"{GLANCES}/api/{version}/{name}", timeout=3) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    raise LookupError(name)


def optional(name: str) -> Any:
    try:
        return glances(name)
    except (OSError, ValueError, LookupError):
        return None


def vitals() -> dict[str, Any]:
    """Names only: command lines can hold passwords, so they never leave the server."""
    rows = [{"pid": p.get("pid"), "name": p.get("name") or "?", "user": p.get("username") or "",
             "cpu": round(p.get("cpu_percent") or 0, 1), "mem": round(p.get("memory_percent") or 0, 1)}
            for p in glances("processlist")]
    rows.sort(key=lambda r: (r["cpu"], r["mem"]), reverse=True)
    cpu, mem = optional("cpu") or {}, optional("mem") or {}
    gpu = (optional("gpu") or [{}])[0]
    temps = [s["value"] for s in optional("sensors") or []
             if s.get("type") == "temperature_core" and isinstance(s.get("value"), (int, float))]
    return {"cpu": cpu.get("total"), "mem": mem.get("percent"), "gpu": gpu.get("proc"),
            "temp": max(temps) if temps else None, "uptime": optional("uptime"),
            "count": len(rows), "processes": rows[:15]}


def tapo(path: str, body: bytes | None = None) -> tuple[int, Any]:
    request = urllib.request.Request(TAPO + path, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=25) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return 502, {"error": "tapo"}
    except (OSError, ValueError):
        return 502, {"error": "tapo"}


_cache: dict[str, tuple[float, Any]] = {}
_reading = threading.Lock()  # one big file at a time
_locks = {"printers": threading.Lock(), "vitals": threading.Lock()}


def cached(key: str, seconds: float, make: Any) -> Any:
    """Several open tabs shouldn't mean several times the load."""
    with _locks[key]:
        then, value = _cache.get(key, (0.0, None))
        if time.monotonic() - then > seconds or value is None:
            value = make()
            _cache[key] = (time.monotonic(), value)
        return value


@lru_cache(maxsize=32)
def packed(path: Path, _changed: float) -> bytes:
    return gzip.compress(path.read_bytes(), 6)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "desk-hud"
    sys_version = ""

    def reply(self, code: int, kind: str, body: bytes, zipped: bool = False) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data: blob:; connect-src 'self' blob:")
        if zipped:
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, code: int, data: Any) -> None:
        self.reply(code, "application/json", json.dumps(data).encode())

    def is_owner(self) -> bool:
        """Tailscale Serve sets this header itself and drops any copy the visitor sends.
        That holds only while this server listens on 127.0.0.1."""
        logins = self.headers.get_all("Tailscale-User-Login") or []
        return bool(OWNER) and len(logins) == 1 and logins[0].strip().lower() == OWNER

    def do_POST(self) -> None:  # noqa: N802
        self.close_connection = True  # a refused body is left unread
        if not self.is_owner():
            return self.reply_json(403, {"error": "owner-only"})
        # Another website open in the owner's browser must not be able to press the buttons.
        origin = urlsplit(self.headers.get("Origin", "")).netloc
        if not origin or origin != self.headers.get("Host") or self.headers.get("X-Desk-Hud") != "1":
            return self.reply_json(403, {"error": "origin"})
        name = re.fullmatch(r"/api/plugs/([a-z]+)", self.path)
        length = self.headers.get("Content-Length", "")
        if not name or not length.isdecimal() or int(length) > 200:
            return self.reply_json(400, {"error": "bad-request"})
        return self.reply_json(*tapo(f"/plugs/{name[1]}", self.rfile.read(int(length))))

    def do_GET(self) -> None:  # noqa: N802 (name set by http.server)
        path = urlsplit(self.path).path
        if path == "/api/printers":
            data = cached("printers", 4, printers)
            if not self.is_owner():  # others see the progress, not what is being printed
                data = {name: {**facts, "job": {**facts["job"], "file": None, "shape": None}} if facts.get("job") else facts
                        for name, facts in data.items()}
            return self.reply_json(200, data)
        if path == "/api/plugs":
            return self.reply_json(*tapo("/plugs")) if self.is_owner() else self.reply_json(403, {"error": "owner-only"})
        if path.startswith("/api/shape/"):
            if not self.is_owner():
                return self.reply_json(403, {"error": "owner-only"})
            name = path.rsplit("/", 1)[1]
            if name not in [known[0] for known in _shapes.copy().values()]:
                return self.reply_json(404, {"error": "not found"})
            try:
                with _reading:
                    body = object_shape(name)
            except (OSError, ValueError, LookupError, StopIteration):
                return self.reply_json(502, {"error": "shape"})
            return self.reply(200, "application/octet-stream", body, zipped=True)
        if path == "/api/vitals":
            try:
                return self.reply_json(200, cached("vitals", 1.5, vitals))
            except (OSError, ValueError, LookupError):
                return self.reply_json(503, {"error": "glances"})
        file = (STATIC / (path.lstrip("/") or "index.html")).resolve()
        if not file.is_relative_to(STATIC.resolve()) or not file.is_file():
            return self.reply_json(404, {"error": "not found"})
        kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if "gzip" in self.headers.get("Accept-Encoding", "") and file.suffix != ".woff2":
            return self.reply(200, kind, packed(file, file.stat().st_mtime), zipped=True)
        return self.reply(200, kind, file.read_bytes())

    def log_message(self, *_: Any) -> None:
        """Polling would fill the Docker log."""


if __name__ == "__main__":
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("model/gltf-binary", ".glb")
    print(f"Desk HUD on port {PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
