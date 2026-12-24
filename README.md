<img width="100%" alt="Two 3D printers with the NAS server between them" src="https://github.com/user-attachments/assets/31890928-809d-4e94-847b-02b89cb41404" />

# Homelab

A single-node, Docker-based home server that I build, run and maintain: NAS storage for the household, remote access to two 3D printers, a modded Minecraft server that sleeps when nobody is playing, a local LLM, and a 3D dashboard of my desk that I wrote to tie it together.

This repo documents how it is built and why. Everything under `stacks/`, `scripts/` and `host/` is a sanitized copy of what is actually running: secrets, IP addresses, MAC addresses, user names and the tailnet name are replaced by placeholders.

> **December 2026: rebuilt.** The system drive died, so the server was reinstalled on a new SSD; the data disk survived. This describes the new install. What the old one ran and this one doesn't is listed under [What changed in the rebuild](#what-changed-in-the-rebuild).

## Contents

1. [At a glance](#at-a-glance)
2. [Components](#components)
3. [Architecture](#architecture)
4. [Services](#services)
5. [Networking and access](#networking-and-access)
6. [Storage and data layout](#storage-and-data-layout)
7. [Host layer](#host-layer)
8. [Automation](#automation)
9. [Security](#security)
10. [What changed in the rebuild](#what-changed-in-the-rebuild)
11. [Repo layout](#repo-layout)
12. [Reproducing it](#reproducing-it)

## At a glance

| | |
|---|---|
| Hardware | AMD Ryzen 5 2600 (6C/12T), 16 GB RAM, GTX 1050 Ti, 120 GB SSD (OS) + 5 TB HDD (data) |
| OS | Debian 13, kernel 6.12 |
| Runtime | Docker + Compose, one compose project per service |
| Remote access | Tailscale, with no Funnel endpoints; OctoEverywhere for one printer |
| Dashboards | Desk HUD (my own), Homepage, Portainer |
| Idle footprint | About 0.7 GB of RAM for all containers while Minecraft sleeps |

## Components

<table>
<tr>
<td width="480" valign="top">

<img width="1127" height="1176" alt="WhatsApp Image 2026-12-05 at 23 03 07" src="https://github.com/user-attachments/assets/877ff3bf-3154-40fd-b90b-2c1535652f99" />

</td>
<td valign="top">

* CPU: AMD Ryzen 5 2600
* Motherboard: Gigabyte B450M DS3H (AM4)
* RAM: 16GB DDR4
* GPU: GTX 1050 Ti, on a PCIe x4 slot
* OS drive: Patriot Burst Elite 120GB SSD
* Storage: Seagate 5TB enterprise HDD, mounted at `/mnt/storage`
* Case: custom 3D-printed
* Software: headless Debian Trixie, with every service running in Docker Compose

</td>
</tr>
</table>

## Architecture

```mermaid
flowchart TB
    subgraph clients[My devices]
        phone[Phone]
        pc[PC / laptop]
    end
    lan([LAN clients])

    phone & pc ==>|Tailscale / WireGuard| serve
    lan --> smb & router

    subgraph host[Debian host]
        serve[Tailscale serve]
        serve --> hud[Desk HUD]
        serve --> hp[Homepage]
        serve --> pt[Portainer]
        serve --> op[OctoPrint]
        serve --> ol[Ollama]
        serve --> so[printer relays]
        hud --> gl[Glances]
        hud --> tapo[tapo]
        hud --> op
        router[mc-router] -->|wakes and stops| mc[Minecraft]
        smb[Samba]
        oe[OctoEverywhere companion]
        cron[cron: update-printer-ip]
    end

    op -->|USB| ender[Ender-3 V3 SE]
    so & oe & hud --> cc[Centauri Carbon]
    cron -.->|finds it by MAC| cc
    tapo --> plugs[Smart plugs]
```

The design rules are few and applied everywhere:

- **One compose project per service**, so each can be rebuilt, broken or moved without touching the others.
- **Data on the big disk**, in `/mnt/storage/<service>/`, as bind mounts. This is what made the rebuild easy: the system drive was lost and the service data was not.
- **Private by default.** Web services are reached over Tailscale, and nothing uses Tailscale Funnel.
- **Containers bind to localhost** wherever possible, and Tailscale publishes them. Localhost always exists at boot, so a container never fails because `tailscaled` was not up yet.

## Services

| Service | Purpose | Reached via | Config |
|---|---|---|---|
| Desk HUD | 3D model of my desk with live printer and server status | Tailnet HTTPS :8445 | [`stacks/desk-hud`](stacks/desk-hud) |
| Homepage | Service launcher | Tailnet HTTPS :3443 | [`stacks/homepage`](stacks/homepage) |
| Portainer | Container management and logs | Tailnet HTTPS :9443 | [`stacks/portainer`](stacks/portainer) |
| OctoPrint | USB-connected Ender-3 V3 SE | Tailnet HTTPS :10000 | [`stacks/octoprint`](stacks/octoprint) |
| OctoEverywhere companion + relays | Remote access to the network-attached Centauri Carbon | Outbound + tailnet :80, :3030, :3031 | [`stacks/elegoo-connect`](stacks/elegoo-connect) |
| Minecraft + mc-router | Modded server that sleeps when empty | LAN / tailnet :25565 | [`stacks/minecraft`](stacks/minecraft) |
| Ollama | Local LLM runtime | Tailnet :11434 | [`stacks/ollama`](stacks/ollama) |
| Glances | Process, CPU, RAM and GPU data for Desk HUD | Localhost only | [`stacks/glances`](stacks/glances) |
| tapo | Reads and switches the smart plugs for Desk HUD | Localhost only | [`stacks/tapo`](stacks/tapo) |
| Samba | NAS shares: one per person plus a shared one | LAN / tailnet :445 | [`host/smb.conf`](host/smb.conf) |

Notes on the less obvious ones:

**Desk HUD.** A three.js page showing my desk in 3D. Pressing a printer opens its web interface; pressing the server shows live processes, temperatures and GPU use. While a printer runs, the model shows the real object growing on the bed, built from the sliced file. The backend is Python using only the standard library, in a read-only container with every capability dropped. The desk model is generated by code, in [`desk-model`](desk-model). See [its README](stacks/desk-hud/README.md) for where each value comes from.

**Smart plugs.** The two printers and the server sit behind Tapo plugs. The `tapo` container has no login, so it listens on localhost only, and Desk HUD passes requests on for a single Tailscale login. Each plug is checked by MAC address before use, and the server's own plug is view-only, so the server can't switch itself off.

**Minecraft.** The Better MC [BMC6] pack on NeoForge. It is the heaviest thing on the box, so `mc-router` owns port 25565, stops the server after 5 minutes with nobody on, and starts it again when someone joins (about a minute). Starting containers normally means handing over the Docker socket, which equals root. Here the router goes through a socket proxy on an internal network, and [`socket-proxy.cfg`](stacks/minecraft/socket-proxy.cfg) allows only reading, starting and stopping containers.

**Printers.** The Ender is driven by OctoPrint over USB serial. The Centauri Carbon is on the network: small relays put its web interface, control socket and video on the tailnet. The web and control relays are [`tee.py`](stacks/elegoo-connect/tee.py), which also keeps a copy of the gcode a slicer uploads, because the printer refuses downloads while it prints and Desk HUD needs the file to draw the object. Its address changes, so a cron script keeps the config pointed at it (see [automation](#automation)).

**Ollama.** Runs `gemma4:e4b` at about 10 tokens/s, on the CPU. The GPU is passed into the container, but this Ollama version needs NVIDIA driver 570 or newer and Debian 13 ships 550.

## Networking and access

| Path | What uses it |
|---|---|
| Tailscale (WireGuard) | All my own devices, anywhere; the default for everything |
| LAN | Samba and Minecraft |

How services are published on the tailnet ([`host/tailscale-serve.sh`](host/tailscale-serve.sh)):

| Tailnet port | Backend | Service |
|---|---|---|
| 3443 (HTTPS) | `localhost:3000` | Homepage |
| 8445 (HTTPS) | `localhost:8095` | Desk HUD |
| 9443 (HTTPS) | `localhost:9443` | Portainer |
| 10000 (HTTPS) | `localhost:5000` | OctoPrint |
| 11434 (HTTP) | `localhost:11434` | Ollama |
| 80, 3030, 3031 (TCP) | same port on localhost | Centauri Carbon web, control, video |

For the HTTPS ports Tailscale terminates TLS and provides the certificates, so there is no certificate management on the host.

Desk HUD and Glances use host networking: Desk HUD needs to reach the printer and the localhost-only services, and Glances reports on the host itself.

## Storage and data layout

| Disk | Size | Holds |
|---|---|---|
| SSD (`/`) | 120 GB | OS, Docker images and containers, compose files in `~/docker/<service>/` |
| HDD (`/mnt/storage`) | 5 TB | NAS shares and per-service data |

- Compose files: `~/docker/<service>/docker-compose.yml`
- Data: `/mnt/storage/<service>/`
- The data disk is mounted with `nofail`, so the server still boots if the disk is missing.
- Samba has a recycle bin: files deleted over the network move to `.deleted` in the same share.

**Backups.** There is no off-site backup, and the data disk has no redundancy. Configuration is kept in Git so the system can be rebuilt. A proper 3-2-1 backup of the data is the biggest open gap.

## Host layer

| Component | Role |
|---|---|
| `tailscaled` | Private networking and `serve` |
| `smbd` | NAS shares |
| `sshd` | Remote administration |
| `ufw` | Host firewall, deny by default ([`host/ufw.sh`](host/ufw.sh)) |
| `fail2ban` | Bans repeated failed SSH logins |
| `unattended-upgrades` | Automatic security updates |
| `cron` | Runs the printer address updater |
| NVIDIA driver + container toolkit | GPU access for Ollama and Glances |

## Automation

**update-printer-ip** ([`scripts/update-printer-ip.sh`](scripts/update-printer-ip.sh)) runs every 2 minutes. It does a cheap TCP probe of the printer's last known address. Only if that fails does it ping the subnet, find the printer by MAC in the neighbour table, rewrite the `.env` file and restart the stack. `flock` stops two runs overlapping.

**Minecraft sleep and wake** is handled by `mc-router`, described [above](#services).

## Security

- Tailscale Funnel is not used; access is over the tailnet or the LAN. The one exception is the Centauri Carbon, which is also reachable through the OctoEverywhere cloud service.
- Services without a login of their own bind to localhost and are only reachable through `tailscale serve`.
- Samba accepts connections only from the LAN and the tailnet, and never maps unknown users to a guest.
- The containers I wrote run as a normal user, read-only, with all capabilities dropped and `no-new-privileges`.
- The host firewall denies incoming traffic by default and allows SSH and Samba from the LAN. Docker's published ports and tailnet traffic bypass `ufw`, so those are limited by what each container publishes and by Tailscale's access rules.
- Security updates install automatically, except Docker and NVIDIA packages, which can restart containers or break GPU access until a reboot.
- I audit the host with [Lynis](https://cisofy.com/lynis/); the current hardening index is 67 out of 100.
- Secrets live in `.env` and `.secrets` files outside Git.

## What changed in the rebuild

| Before | Now |
|---|---|
| Homarr | Homepage, Desk HUD and Portainer |
| Ollama as a host service | Ollama in a container |
| Samba in a container | Samba on the host, with per-person shares |
| Glances as a host service | Glances in a container, localhost only |
| One public endpoint through Funnel (ko-sync) | No Funnel endpoint |

Not part of the current install: Nextcloud, Syncthing, Pi-hole, ko-sync, the webcam stream, and the `wellness-alert` health checks with ntfy alerts.

## Repo layout

```
stacks/        sanitized compose files and app code, one folder per service
desk-model/    code that generates the 3D desk model
scripts/       printer address updater
host/          firewall, fail2ban, update, kernel and Samba config, fstab line, cron job, Tailscale publishing commands
```

## Reproducing it

Each stack is independent. Copy a folder to `~/docker/<service>/`, create its `.env` or `.secrets` file from the `.example` next to it if there is one, create its data directory under `/mnt/storage/`, and run `docker compose up -d`. Desk HUD also needs an `octoprint.secrets` file and the `elegoo-connect` folder beside it.

Replace placeholders such as `<TAILSCALE_IP>`, `<LAN_SUBNET>`, `<PRINTER_IP>`, `<PRINTER_MAC>` and `<HOST>.<TAILNET>` with your own values. Then run `host/tailscale-serve.sh`, and install `scripts/update-printer-ip.sh` to `/usr/local/bin/` and `host/update-printer-ip` to `/etc/cron.d/`.
