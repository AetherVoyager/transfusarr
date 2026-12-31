"""A pretend tracker (https://localhost:9443) and qBittorrent (http://127.0.0.1:18080) for tests and screenshots.

Needs demo.crt and demo.key in the working directory. All names are freely licensed films or Linux images.
"""
import hashlib, json, os, random, re, ssl, threading, time, urllib.parse as up
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GB = 1 << 30
START = time.time()
LOCK = threading.Lock()
HELD, RELEASES, BYTES = {}, [], {"up": 0}


def add(name, gb, seeded_d=0.0, ratio=0.0, left=0.0, state="uploading", tags="transfusarr"):
    h = hashlib.sha1(name.encode()).hexdigest()
    HELD[h] = dict(hash=h, name=name, category="demo", tags=tags, state=state, size=int(gb * GB), uploaded=int(gb * GB * ratio),
                   seeding_time=int(seeded_d * 86400), amount_left=int(left * GB), up_limit=0, num_complete=1 if name.startswith("Big.Buck") else 5)


add("Big.Buck.Bunny.2008.2160p.WEB-DL.AV1", 8.4, 7.9, 2.31)
add("Sintel.2010.1080p.BluRay.x265", 5.2, 5.2, 3.08)
add("Tears.of.Steel.2012.2160p.WEB-DL.HEVC", 11.7, 3.4, 1.12)
add("Cosmos.Laundromat.2015.1080p.WEB.H264", 3.1, 1.6, 0.74, state="stalledUP")
add("Spring.2019.2160p.WEB-DL.HEVC", 6.6, 0.0, 0.05, left=2.3, state="downloading")
add("Not.Ours", 1, 99, 9, tags="")


def release(name, gb, free=True):
    with LOCK:
        i = str(4100 + len(RELEASES))
        RELEASES.append(dict(id=i, attributes=dict(name=name, size=int(gb * GB), freeleech="100%" if free else "0%",
                                                   download_link=f"https://localhost:9443/torrent/download/{i}.key")))
        return i


for n, g in [("Elephants.Dream.2006.1080p.WEB.H264", 2.2), ("Caminandes.2013.1080p.WEB.H264", 1.1)]:
    release(n, g)


def content(i): return hashlib.sha256(i.encode()).digest() * 8192


def torrent(i):
    """A real little torrent, so that real clients take it too. Its content is content(i)."""
    b = content(i)
    pieces = b"".join(hashlib.sha1(b[k:k + 16384]).digest() for k in range(0, len(b), 16384))
    url, name = os.environ.get("DEMO_ANNOUNCE", "http://127.0.0.1:1/announce").encode(), i.encode() + b".bin"
    return (b"d8:announce%d:%s4:infod6:lengthi%de4:name%d:%s12:piece lengthi16384e6:pieces%d:%s7:privatei1eee"
            % (len(url), url, len(b), len(name), name, len(pieces), pieces))


class Base(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a): pass

    def out(self, code, body, kind="application/json", extra=()):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        for k, v in [("Content-Type", kind), ("Content-Length", str(len(b))), *extra]: self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def body(self): return self.rfile.read(int(self.headers.get("Content-Length", 0)))


class Tracker(Base):
    def do_GET(self):
        p = up.urlparse(self.path)
        if p.path == "/ctl/release":
            q = dict(up.parse_qsl(p.query))
            return self.out(200, release(q["name"], float(q["gb"]), q.get("free", "1") == "1"))
        if p.path == "/ctl/seeders":
            for t in HELD.values():
                if t["name"].startswith("Big.Buck"): t["num_complete"] = 2
            return self.out(200, {})
        if m := re.match(r"/torrent/download/(\d+)\.key$", p.path):
            return self.out(200, torrent(m[1]), "application/x-bittorrent")
        if p.path == "/1/api":  # what Prowlarr would answer
            if dict(up.parse_qsl(p.query)).get("apikey") != "feed-key": return self.out(401, "")
            rows = "".join(f'<item><title>{r["attributes"]["name"]}</title><guid>https://localhost:9443/torrents/{r["id"]}</guid><size>{int(r["attributes"]["size"])}</size><enclosure url="{r["attributes"]["download_link"]}" length="1" type="application/x-bittorrent" /><torznab:attr name="minimumseedtime" value="432000" /><torznab:attr name="downloadvolumefactor" value="0" /></item>' for r in RELEASES[::-1])
            return self.out(200, f'<?xml version="1.0"?><rss><channel>{rows}</channel></rss>', "application/rss+xml")
        if self.headers.get("Authorization") != "Bearer demo-token": return self.out(401, {})
        if p.path == "/api/torrents/filter": return self.out(200, {"data": RELEASES[::-1][:25]})
        for r in RELEASES:
            if p.path == "/api/torrents/" + r["id"]: return self.out(200, r)
        self.out(404, {})


class Client(Base):
    def ok(self):
        good = "SID=demo" in (self.headers.get("Cookie") or "")
        if not good: self.out(403, "Forbidden")
        return good

    def do_GET(self):
        if not self.ok(): return
        if "torrents/info" in self.path:
            tag = dict(up.parse_qsl(up.urlparse(self.path).query)).get("tag")
            return self.out(200, [t for t in HELD.values() if t["tags"] == tag])
        if "sync/maindata" in self.path:
            BYTES["up"] += 1 << 20
            return self.out(200, {"server_state": {"free_space_on_disk": 412 * GB, "alltime_ul": 900 * GB + BYTES["up"]}})
        self.out(404, "")

    def do_POST(self):
        b = self.body()
        if self.path.endswith("auth/login"):
            good = b"username=demo&password=demo-only" == b
            return self.out(200, "Ok." if good else "Fails.", "text/plain", [("Set-Cookie", "SID=demo; path=/")] if good else [])
        if not self.ok(): return
        if self.path.endswith("torrents/add"):
            i = re.search(rb"4:name\d+:(\d+)\.bin", b)[1].decode()
            r = next(r for r in RELEASES if r["id"] == i)["attributes"]
            add(r["name"], r["size"] / GB, left=r["size"] / GB * .8, state="downloading")
            assert b'name="tags"\r\n\r\ntransfusarr\r\n' in b
            return self.out(200, "Ok.", "text/plain")
        q = dict(up.parse_qsl(b.decode()))
        for h in q.get("hashes", "").split("|"):
            if h in HELD and self.path.endswith("torrents/delete"): del HELD[h]
            if h in HELD and self.path.endswith("setUploadLimit"): HELD[h]["up_limit"] = int(q["limit"])
        self.out(200, "")


tracker = ThreadingHTTPServer(("127.0.0.1", 9443), Tracker)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("demo.crt", "demo.key")
tracker.socket = ctx.wrap_socket(tracker.socket, server_side=True)
threading.Thread(target=tracker.serve_forever, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", 18080), Client).serve_forever()
