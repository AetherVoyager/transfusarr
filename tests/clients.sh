#!/bin/bash
# Real Transmission and Deluge for tests/clients.py, in containers that only this machine can reach.
# Usage: clients.sh start DIR | clients.sh stop DIR
set -e
D=$2; [ -n "$D" ] || exit 2
docker rm -f tfr-tr tfr-de >/dev/null 2>&1 || true
docker network rm tfr-net >/dev/null 2>&1 || true
[ "$1" = start ] || exit 0
rm -rf "$D"; mkdir -p "$D"/{tr,de} "$D"/dl/{complete,incomplete,de}
cat > "$D/de/track.py" <<"P"
# A tiny tracker: hands out the peers it knows and says that 3 seeders exist.
import socket, urllib.parse as up
from http.server import *
KNOWN = {}
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        q = up.parse_qs(up.urlparse(s.path).query, encoding="latin-1")
        me = (s.client_address[0], int(q["port"][0])); all_ = KNOWN.setdefault(q["info_hash"][0], set())
        p = b"".join(socket.inet_aton(a) + n.to_bytes(2, "big") for a, n in all_ if a != me[0]); all_.add(me)
        b = b"d8:completei3e10:incompletei0e8:intervali30e12:min intervali5e5:peers%d:%se" % (len(p), p)
        s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
HTTPServer(("0.0.0.0", 7000), H).serve_forever()
P
chown -R 1000:1000 "$D"
docker network create tfr-net >/dev/null
R="docker run -d --network tfr-net -e PUID=1000 -e PGID=1000 -v $D/dl:/downloads"
$R --name tfr-de --memory 400m -p 127.0.0.1:18112:8112 -v "$D/de:/config" lscr.io/linuxserver/deluge:latest >/dev/null
$R --name tfr-tr --memory 200m -e USER=demo -e PASS=demo-only -p 127.0.0.1:19091:9091 -v "$D/tr:/config" lscr.io/linuxserver/transmission:latest >/dev/null
for _ in $(seq 80); do curl -s -m 3 -o /dev/null http://127.0.0.1:18112/ && curl -s -m 3 -o /dev/null http://127.0.0.1:19091/ && break; sleep 1; done
docker exec -d tfr-de python3 /config/track.py
