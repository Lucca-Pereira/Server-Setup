#!/bin/sh
# Publishes the localhost-only services inside the tailnet. Nothing here uses Funnel.
tailscale serve --bg --https=3443 http://localhost:3000                 # Homepage
tailscale serve --bg --https=8445 http://localhost:8095                 # Desk HUD
tailscale serve --bg --https=9443 https+insecure://localhost:9443       # Portainer
tailscale serve --bg --https=10000 http://127.0.0.1:5000                # OctoPrint
tailscale serve --bg --http=11434 http://localhost:11434                # Ollama
for p in 80 3030 3031; do                                              # Centauri Carbon
  tailscale serve --bg --tcp=$p tcp://127.0.0.1:$p
done
