#!/bin/bash
# Find the Centauri Carbon by MAC when its IP changes, then restart its stack.
MAC="<PRINTER_MAC>"
DIR="/home/<USER>/docker/elegoo-connect"
IFACE="<LAN_INTERFACE>"
old=$(sed -n 's/^PRINTER_IP=//p' "$DIR/.env")
timeout 3 bash -c "</dev/tcp/$old/3030" 2>/dev/null && exit 0
for net in "<LAN_PREFIX>"; do   # e.g. 192.168.1, one entry per /24
  for d in $(seq 1 254); do ping -c1 -W1 $net.$d >/dev/null 2>&1 & done
  wait
done
new=$(ip -4 neigh show dev $IFACE | awk -v m=$MAC 'tolower($3)==m {print $1; exit}')
[ -z "$new" ] || [ "$new" = "$old" ] && exit 0
echo "PRINTER_IP=$new" > "$DIR/.env"
docker compose --project-directory "$DIR" up -d
logger -t update-printer-ip "printer moved $old -> $new"
