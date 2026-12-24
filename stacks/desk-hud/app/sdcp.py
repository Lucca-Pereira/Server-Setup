"""Reads the Centauri's status over its own protocol (SDCP on a websocket, port 3030).

It sends one message, command 0 "send me your status", and hangs up. It never sends a print command.
The same port also hands out the sliced files, at /local/<name>.
"""
from __future__ import annotations

import base64
import json
import os
import socket
import time
import urllib.request
import uuid
from typing import Any
from urllib.parse import quote

IDLE, PAUSING, PAUSED, STOPPED, COMPLETE = 0, 5, 6, 8, 9
_boards: dict[str, str] = {}  # address -> the id the printer wants in each request


def board_id(ip: str) -> str:
    if ip not in _boards:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(2)
            s.connect((ip, 3000))
            s.send(b"M99999")
            _boards[ip] = str(json.loads(s.recv(8192))["Data"]["MainboardID"])
    return _boards[ip]


def frame(opcode: int, data: bytes) -> bytes:
    """Clients must mask what they send."""
    size = bytes([0x80 | len(data)]) if len(data) < 126 else b"\xfe" + len(data).to_bytes(2, "big")
    mask = os.urandom(4)
    return bytes([0x80 | opcode, size[0] | 0x80]) + size[1:] + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data))


def messages(s: socket.socket, pending: Any, until: float) -> Any:
    def take(n: int) -> bytes:
        if time.monotonic() > until:
            raise TimeoutError
        data = pending.read(n)
        if len(data) < n:
            raise ConnectionError("closed")
        return data

    text = b""
    while True:
        head = take(2)
        size = head[1] & 0x7F
        if size >= 126:
            size = int.from_bytes(take(2 if size == 126 else 8), "big")
        if size > 1_000_000:
            raise ConnectionError("too big")
        data, opcode = take(size), head[0] & 0x0F
        if opcode == 8:
            raise ConnectionError("closed")
        if opcode == 9:
            s.sendall(frame(10, data))
        elif opcode in (0, 1):
            text += data
            if head[0] & 0x80:
                yield text
                text = b""


def status(ip: str) -> dict[str, Any]:
    board = board_id(ip)
    try:
        with socket.create_connection((ip, 3030), timeout=2) as s, s.makefile("rb") as pending:
            key = base64.b64encode(os.urandom(16)).decode()
            s.sendall((f"GET /websocket HTTP/1.1\r\nHost: {ip}:3030\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            if b" 101 " not in pending.readline(1000):
                raise ConnectionError("refused")
            while pending.readline(1000).strip():
                pass
            s.sendall(frame(1, json.dumps({
                "Id": uuid.uuid4().hex, "Topic": f"sdcp/request/{board}",
                "Data": {"Cmd": 0, "Data": {}, "RequestID": uuid.uuid4().hex, "MainboardID": board,
                         "TimeStamp": int(time.time()), "From": 1}}).encode()))
            for text in messages(s, pending, time.monotonic() + 4):
                message = json.loads(text)
                if isinstance(message.get("Status"), dict):
                    s.sendall(frame(8, b"\x03\xe8"))
                    return message["Status"]
    except (OSError, ValueError):
        _boards.pop(ip, None)  # another printer may have this address by now
        raise
    raise ConnectionError("no status")


def file_url(ip: str, path: str) -> str:
    return f"http://{ip}:3030" + quote(path if path.startswith("/") else f"/local/{path}")


def file_facts(ip: str, path: str) -> tuple[int, str]:
    """Size and version of a sliced file, by asking for its first byte only."""
    request = urllib.request.Request(file_url(ip, path), headers={"Range": "bytes=0-0"})
    with urllib.request.urlopen(request, timeout=3) as r:
        return int(r.headers.get("Content-Range", "").rpartition("/")[2]), r.headers.get("ETag", "")


def job(ip: str) -> dict[str, Any]:
    """`path` and `task` are for the server only."""
    now = status(ip)
    info = now.get("PrintInfo") or {}
    machine = now.get("CurrentStatus")
    machine = machine if isinstance(machine, list) else [machine]
    state = info.get("Status")
    # Codes differ between firmware versions, so whatever isn't certainly at rest counts as busy.
    resting = state in (IDLE, STOPPED, COMPLETE) and all(m in (0, 8) for m in machine)
    total, done = info.get("TotalTicks") or 0, info.get("CurrentTicks") or 0
    return {"connected": True, "busy": not resting, "paused": state in (PAUSING, PAUSED), "finished": state == COMPLETE,
            "file": str(info.get("Filename") or "").rsplit("/", 1)[-1] or None,
            "path": str(info.get("Filename") or ""), "task": str(info.get("TaskId") or ""),
            "percent": info.get("Progress"), "left": total - done if total > done else None,
            "layer": info.get("CurrentLayer"), "layers": info.get("TotalLayer") or None,
            "nozzle": now.get("TempOfNozzle"), "bed": now.get("TempOfHotbed")}
