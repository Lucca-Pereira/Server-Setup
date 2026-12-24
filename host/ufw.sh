#!/bin/sh
# Host firewall. Ports published by Docker (25565) and tailnet traffic bypass ufw.
L="<LAN_SUBNET>"
ufw default deny incoming
ufw default allow outgoing
ufw allow in on tailscale0 comment 'tailnet (limit in Tailscale ACLs)'
ufw allow 41641/udp comment 'Tailscale direct'
ufw allow from $L to any port 22 proto tcp comment 'SSH LAN'
ufw allow in on "<LAN_INTERFACE>" from fe80::/10 to any port 22 proto tcp comment 'SSH LAN v6'
ufw allow from $L to any port 139,445 proto tcp comment 'Samba LAN'
ufw allow from $L to any port 137,138 proto udp comment 'Samba names LAN'
ufw --force enable
