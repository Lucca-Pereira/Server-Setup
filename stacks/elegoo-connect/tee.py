"""Forwards one port to the Centauri, and keeps a copy of the gcode that a slicer sends through it.

The bytes are passed on untouched. The copy is made on the side, from a queue: if anything goes wrong there,
the copy is dropped and the upload carries on. Desk HUD draws the object from the copy, because the printer
refuses to hand out files while it prints.

Usage: tee.py <port> <printer address>. Standard library only.
"""
from __future__ import annotations

import hashlib
import os
import queue
import re
import socket
import sys
import threading
import time
from email.parser import BytesHeaderParser
from pathlib import Path

FOLDER = Path(os.getenv("GCODE_DIR", "/gcode"))
MAX_FILE = 300_000_000   # the same limit as Desk HUD
MAX_PIECE = 64_000_000   # slicers send pieces of about 1 MB
KEEP = 20                # copies; the oldest go first
BLOCK = 65536

_uploads: dict[str, dict[int, int]] = {}  # upload id -> offset and length of each piece so far
_lock = threading.Lock()


def log(*words: object) -> None:
    print(*words, flush=True)


def fields(kind: str, body: bytes) -> dict[str, tuple[str, bytes]]:
    """The parts of a multipart form: name -> (file name, content)."""
    mark = re.search(r'boundary="?([^";]+)', kind)
    if not mark:
        return {}
    found = {}
    for part in (b"\r\n" + body).split(b"\r\n--" + mark[1].encode())[1:-1]:
        head, _, content = part.removeprefix(b"\r\n").partition(b"\r\n\r\n")
        what = re.search(rb'content-disposition:[^\r\n]*', head, re.I)
        name = re.search(rb'[; ]name="([^"]*)"', what[0]) if what else None
        file = re.search(rb'filename="([^"]*)"', what[0]) if what else None
        if name:
            found[name[1].decode()] = (file[1].decode() if file else "", content)
    return found


def save(form: dict[str, tuple[str, bytes]]) -> None:
    """Put one piece in place; when the file is whole and its MD5 is right, give it its real name."""
    text = {name: value.decode().strip() for name, (file, value) in form.items() if not file}
    name, data = form["File"]
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    offset, total, md5 = int(text["Offset"]), int(text["TotalSize"]), text["S-File-MD5"].lower()
    if not name.lower().endswith(".gcode") or name.startswith(".") or "\0" in name:
        return
    if not 0 < total <= MAX_FILE or offset < 0 or offset + len(data) > total:
        raise ValueError("odd size")
    key = hashlib.sha256(f"{text['Uuid']}|{name}|{md5}|{total}".encode()).hexdigest()[:24]
    part = FOLDER / f".{key}.part"
    with _lock:
        with os.fdopen(os.open(part, os.O_RDWR | os.O_CREAT, 0o644), "r+b") as f:
            f.seek(offset)
            f.write(data)
        pieces = _uploads.setdefault(key, {})
        pieces[offset] = len(data)
        if sum(pieces.values()) < total:
            return
        del _uploads[key]
        with part.open("rb") as f:
            right = hashlib.file_digest(f, "md5").hexdigest() == md5
        if not right:
            part.unlink()
            raise ValueError("MD5 differs")
        part.replace(FOLDER / name)
        log("saved", name, total)
        tidy()


def tidy() -> None:
    copies = sorted(FOLDER.glob("[!.]*.gcode"), key=lambda p: p.stat().st_mtime, reverse=True)
    stale = [p for p in FOLDER.glob(".*.part") if time.time() - p.stat().st_mtime > 86400]
    for old in copies[KEEP:] + stale:
        old.unlink(missing_ok=True)


class Copy:
    """Reads along with what the client sends. Never makes the sender wait."""

    def __init__(self) -> None:
        self.blocks: queue.Queue[bytes | None] = queue.Queue(1024)
        self.lost = False
        threading.Thread(target=self.run, daemon=True).start()

    def add(self, block: bytes | None) -> None:
        if not self.lost:
            try:
                self.blocks.put_nowait(block)
            except queue.Full:
                self.lost = True

    def run(self) -> None:
        try:
            self.follow()
        except EOFError:
            pass
        except Exception as e:  # noqa: BLE001 (the copy may fail, the upload may not)
            log("no copy:", repr(e))
        self.lost = True

    def more(self) -> bytes:
        while True:
            try:
                block = self.blocks.get(timeout=30)
            except queue.Empty:
                if self.lost:
                    raise EOFError from None
                continue
            if block is None:
                raise EOFError
            return block

    def follow(self) -> None:
        data = bytearray()
        while True:
            while b"\r\n\r\n" not in data:
                if len(data) > BLOCK * 2:
                    return  # not HTTP
                data += self.more()
            head, _, rest = bytes(data).partition(b"\r\n\r\n")
            first, _, lines = head.partition(b"\r\n")
            headers = BytesHeaderParser().parsebytes(lines + b"\r\n\r\n")
            if headers.get("Upgrade") or headers.get("Transfer-Encoding"):
                return  # a websocket, or something slicers don't send
            size = int(headers.get("Content-Length") or 0)
            wanted = first.startswith(b"POST ") and b"/uploadFile/upload" in first and size <= MAX_PIECE
            data, seen = bytearray(rest), 0
            if wanted:
                while len(data) < size:
                    data += self.more()
                try:
                    save(fields(headers.get("Content-Type", ""), bytes(data[:size])))
                except Exception as e:  # noqa: BLE001
                    log("no copy:", repr(e))
                del data[:size]
            else:
                while seen + len(data) < size:
                    seen += len(data)
                    data = bytearray(self.more())
                del data[:size - seen]


def pump(source: socket.socket, to: socket.socket, copy: Copy | None = None) -> None:
    try:
        while block := source.recv(BLOCK):
            to.sendall(block)
            if copy:
                copy.add(block)
        to.shutdown(socket.SHUT_WR)
    except OSError:
        for s in (source, to):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
    finally:
        if copy:
            copy.add(None)
            copy.lost = True


def serve(client: socket.socket, printer: tuple[str, int]) -> None:
    with client:
        try:
            upstream = socket.create_connection(printer, timeout=10)
        except OSError:
            return
        with upstream:
            upstream.settimeout(None)
            for s in (client, upstream):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            back = threading.Thread(target=pump, args=(upstream, client), daemon=True)
            back.start()
            pump(client, upstream, Copy())
            back.join()


def main(port: int, printer: tuple[str, int]) -> None:
    with socket.create_server(("127.0.0.1", port), backlog=64) as server:
        log(f"127.0.0.1:{port} -> {printer[0]}:{printer[1]}")
        while True:
            client, _ = server.accept()
            threading.Thread(target=serve, args=(client, printer), daemon=True).start()


if __name__ == "__main__":
    main(int(sys.argv[1]), (sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else int(sys.argv[1])))
