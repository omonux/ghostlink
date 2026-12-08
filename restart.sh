#!/bin/bash
cd /home/kali/ghostlink
pkill -f "server.py --port 8443" 2>/dev/null
sleep 1
setsid python3 server.py --port 8443 > /tmp/ghostlink.log 2>&1 < /dev/null &
sleep 3
pgrep -f "server.py --port 8443" | head -1
