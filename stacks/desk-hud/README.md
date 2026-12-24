# Desk HUD

A 3D model of the desk. Press a printer to open its web interface, or the server to see its processes live.
Drag to turn it, right-drag (or two fingers) to slide it, scroll to zoom. Pressing an empty spot resets the view.

## Install

1. Copy this folder to `~/docker/desk-hud` on the server.
2. In `docker-compose.yml`, check that `../elegoo-connect` is the folder whose compose file
   `update-printer-ip.sh` rewrites. If it has another name, change `source:`.
3. Start it and check the log:

       cd ~/docker/desk-hud && docker compose up -d && docker logs desk-hud

4. It only listens on localhost. Publish it inside the tailnet, never with Funnel:

       sudo tailscale serve --bg --https=8445 http://localhost:8095

## Where things come from

| Press | You get | Source |
|---|---|---|
| Ender-3 V3 SE | OctoPrint | port 5000, or 10000 over tailnet HTTPS |
| Centauri Carbon | its own web interface | address read from the elegoo-connect compose file |
| Server | CPU, RAM, GPU, temperature, top 15 processes | Glances on 61208, every 2 s while the panel is open |

If Glances doesn't answer, the server panel offers Homepage (port 3000, or 3443 over tailnet HTTPS) instead.

There is no login. Anyone who can reach the port sees process names and users, but not command lines.
The page changes nothing, except the smart plugs below.

## Print progress

The Ender's file, percentage, time left and temperatures come from OctoPrint. Put an application key (OctoPrint: Settings >
Application Keys) in `octoprint.secrets`, next to `docker-compose.yml`, mode 600. File names are shown only to `OWNER_LOGIN`.
The Centauri's comes from the printer itself (`app/sdcp.py`, port 3030): it only ever asks for the status and the sliced file.

## Smart plugs

The `tapo` container (`~/docker/tapo`) reads and switches them. Desk HUD passes requests on only for the Tailscale
login in `.env` (`OWNER_LOGIN`); everyone else doesn't see the plugs. This relies on listening on 127.0.0.1 behind
`tailscale serve`. The server's own plug is view-only. Switching a printer off always asks first.

## Files

- `app/server.py`: serves the page and `/api/printers`, `/api/vitals` and the owner-only `/api/plugs`. Standard library only.
- `app/sdcp.py`: reads the Centauri's status and finds its sliced file.
- `app/static/app.js`: the panels first, then the 3D scene. Each part is separate and commented.
- `app/static/printing.js`: the growing object and the moving bed, gantry and head. Height and progress are real. A vase
  stands in for the object when its real shape can't be read.
- `app/shape.py`, `app/static/shape.js`: the real object, read once per print from the sliced file: the Ender's in OctoPrint,
  the Centauri's on the printer (`http://<ip>:3030/local/<file>`, no login; undocumented by Elegoo). Only `OWNER_LOGIN` gets it.
  The printer refuses downloads ("device busy") while it prints, so a copy in `/mnt/storage/centauri-gcode` is used first.
  `elegoo-connect/tee.py` makes it when the slicer sends to this server's Tailscale address instead of the printer's own.
- `app/static/desk.glb`: the model. Its nodes carry `machine`, which says what a press opens.
- `app/static/vendor/`: three.js and the font, stored here so the page works without internet.
