#!/bin/bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Free port 8088 if previously left open
fuser -k 8088/tcp 2>/dev/null || true
sleep 0.5

python3 "$DIR/web_server.py" 8088 &
SERVER_PID=$!
sleep 1.5

xdg-open "http://localhost:8088" 2>/dev/null || sensible-browser "http://localhost:8088"
wait $SERVER_PID
