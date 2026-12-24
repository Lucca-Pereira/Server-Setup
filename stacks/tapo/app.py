"""Reads and switches the Tapo plugs over the LAN, for desk-hud."""
import asyncio
import os
import re
import time
from pathlib import Path

from aiohttp import web
from kasa import (AuthenticationError, Credentials, Device, DeviceConfig,
                  DeviceConnectionParameters, DeviceEncryptionType, DeviceFamily, Module)

SECRETS = Path(os.getenv("TAPO_SECRETS", "/run/tapo.secrets"))
FRESH = 4        # seconds a reading is reused
AUTH_WAIT = 300  # after a refused login, so a wrong password isn't hammered


def plain(mac: str) -> str:
    return re.sub(r"[^0-9a-f]", "", mac.lower())


def login() -> Credentials | None:
    values = dict(line.split("=", 1) for line in SECRETS.read_text().splitlines() if "=" in line)
    user, password = values.get("TAPO_USERNAME", "").strip(), values.get("TAPO_PASSWORD", "")
    return Credentials(user, password) if user and password else None


class Problem(Exception):
    pass


class Plug:
    def __init__(self, ip: str, mac: str, mode: str) -> None:
        self.ip, self.mac, self.can_switch = ip, plain(mac), mode == "switch"
        self.device: Device | None = None
        self.lock = asyncio.Lock()
        self.read_at = 0.0
        self.last: dict = {}
        self.refused: tuple[float, float] | None = None  # when, and which version of the secrets file

    async def drop(self) -> None:
        device, self.device, self.read_at = self.device, None, 0.0
        if device:
            try:
                await device.disconnect()
            except Exception:  # noqa: BLE001 (already broken)
                pass

    async def update(self) -> Device:
        """A freshly read device that is certainly the right one. Hold the lock."""
        version = SECRETS.stat().st_mtime
        if self.refused and self.refused[1] == version and time.monotonic() - self.refused[0] < AUTH_WAIT:
            raise Problem("login")
        try:
            async with asyncio.timeout(8):
                if self.device is None:
                    creds = login()
                    if creds is None:
                        raise Problem("no-login")
                    self.device = await Device.connect(config=DeviceConfig(
                        self.ip, timeout=5, credentials=creds,
                        connection_type=DeviceConnectionParameters(
                            DeviceFamily.SmartTapoPlug, DeviceEncryptionType.Klap, login_version=2)))
                await self.device.update()
        except Problem:
            raise
        except AuthenticationError:
            await self.drop()
            self.refused = (time.monotonic(), version)
            raise Problem("login") from None
        except Exception as e:  # noqa: BLE001 (off the network, timed out, ...)
            print(f"{self.ip}: {type(e).__name__}")
            await self.drop()
            raise Problem("unreachable") from None
        self.refused = None
        if plain(self.device.mac) != self.mac:  # the router gave this address to another plug
            await self.drop()
            raise Problem("wrong-device")
        return self.device

    def facts(self, device: Device) -> dict:
        energy = device.modules.get(Module.Energy)
        self.last = {"on": device.is_on, "watts": energy.current_consumption if energy else None,
                     "today": energy.consumption_today if energy else None}
        self.read_at = time.monotonic()
        return self.last

    async def read(self) -> dict:
        async with self.lock:
            try:
                fresh = self.last and time.monotonic() - self.read_at < FRESH
                facts = self.last if fresh else self.facts(await self.update())
                return {**facts, "canSwitch": self.can_switch}
            except Problem as e:
                return {"error": str(e), "canSwitch": self.can_switch}

    async def switch(self, on: bool) -> dict:
        async with self.lock:
            device = await self.update()
            await (device.turn_on() if on else device.turn_off())
            self.read_at = 0.0
            await asyncio.sleep(0.5)
            return self.facts(await self.update())


PLUGS = {name: Plug(*spec.split(",")) for name, spec in (p.split("=", 1) for p in os.environ["PLUGS"].split())}


async def read_all(_: web.Request) -> web.Response:
    return web.json_response(dict(zip(PLUGS, await asyncio.gather(*(p.read() for p in PLUGS.values())))))


async def switch(request: web.Request) -> web.Response:
    plug = PLUGS.get(request.match_info["name"])
    if not plug:
        return web.json_response({"error": "unknown"}, status=404)
    if not plug.can_switch:
        return web.json_response({"error": "view-only"}, status=403)
    try:
        body = await request.json()
    except ValueError:
        body = None
    if not isinstance(body, dict) or not isinstance(body.get("on"), bool):
        return web.json_response({"error": "bad-request"}, status=400)
    # Nothing here knows whether a print is running, so switching off must be confirmed.
    if not body["on"] and body.get("confirmed") is not True:
        return web.json_response({"error": "confirm"}, status=409)
    try:
        facts = await plug.switch(body["on"])
    except Problem as e:
        return web.json_response({"error": str(e)}, status=502)
    except Exception as e:  # noqa: BLE001
        print(f"switch {plug.ip}: {type(e).__name__}")
        return web.json_response({"error": "unreachable"}, status=502)
    print(f"{request.match_info['name']} switched {'on' if body['on'] else 'off'}")
    return web.json_response(facts)


app = web.Application(client_max_size=1024)
app.add_routes([web.get("/plugs", read_all), web.post("/plugs/{name}", switch)])
web.run_app(app, port=8096, access_log=None, print=None)
