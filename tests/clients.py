"""Transfusarr against real Transmission and Deluge (see clients.sh). Expects a fresh Transfusarr as the systemd unit "vdemo",
demo.py with DEMO_ANNOUNCE=http://tfr-de:7000/announce, and the containers' folder as argument."""
import base64, http.cookiejar, importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DL = sys.argv[1] + "/dl"
exec(open(HERE + "/e2e.py").read().split("# the door")[0])
import hashlib
src = open(HERE + "/demo.py").read(); exec(src[src.index("def content"):src.index("class Base")])
os.environ["DEMO_ANNOUNCE"] = "http://tfr-de:7000/announce"
cfg = lambda: json.load(open(D + "config.json"))
s, h, _ = req("/setup", dict(code=code, user="demo", **{"pass": W, "again": W})); jar = h["Set-Cookie"].split(";")[0]

# Direct lines to both clients, to look behind Transfusarr's back.
sid = [""]
def tr(method, **a):
    q = r.Request("http://127.0.0.1:19091/transmission/rpc", json.dumps(dict(method=method, arguments=a)).encode(),
                  {"Authorization": "Basic " + base64.b64encode(b"demo:demo-only").decode(), "X-Transmission-Session-Id": sid[0]})
    try: return json.loads(r.urlopen(q, timeout=20).read())["arguments"]
    except e.HTTPError as x:
        if x.code != 409: raise
        sid[0] = x.headers["X-Transmission-Session-Id"]; return tr(method, **a)
web = r.build_opener(r.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def de(method, *a):
    v = json.loads(web.open(r.Request("http://127.0.0.1:18112/json", json.dumps(dict(method=method, params=a, id=1)).encode(), {"Content-Type": "application/json"}), timeout=20).read())
    if v["error"]: raise RuntimeError(v["error"])
    return v["result"]
def put(folder, i):
    open(f"{DL}/{folder}/{i}.bin", "wb").write(content(i)); os.chown(f"{DL}/{folder}/{i}.bin", 1000, 1000)
tab = lambda: req("/settings?tab=client")[2]

# Go-betweens that can lose the answer to an add, although the client took it.
import http.server, threading
LOSE = dict(tr=0, de=0)
def between(port, to, kind, word):
    class P(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def do_POST(s):
            b = s.rfile.read(int(s.headers["Content-Length"])); keep = {k: v for k, v in s.headers.items() if k.lower() in ("authorization", "cookie", "content-type", "x-transmission-session-id")}
            try: a = r.urlopen(r.Request(f"http://127.0.0.1:{to}{s.path}", b, keep), timeout=30)
            except e.HTTPError as x: a = x
            body = a.read()
            if word in b and a.status == 200 and LOSE[kind]: LOSE[kind] -= 1; s.close_connection = True; s.connection.close(); return
            s.send_response(a.status)
            for k in ("Set-Cookie", "X-Transmission-Session-Id", "Content-Type"):
                if a.headers[k]: s.send_header(k, a.headers[k])
            s.send_header("Content-Length", str(len(body))); s.end_headers(); s.wfile.write(body)
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", port), P).serve_forever, daemon=True).start()
between(19092, 19091, "tr", b"torrent-add"); between(18113, 18112, "de", b"core.add_torrent_file")
release_ = lambda name: ctl(dict(name=name, gb=1.2)).decode().strip('"')
grabbed = lambda name: any(g["name"] == name and g["live"] for g in st()["grabs"])

# signing in
A = dict(url="http://127.0.0.1:19092", user="demo", kind="transmission", name="")
req("/settings/add-client", dict(A, **{"pass": "nope"})); T("Transmission: wrong password", until(lambda: "login was refused" in tab()) is not None)
req("/settings/add-client", dict(A, **{"pass": "demo-only"})); T("Transmission: added", until(lambda: "transmission works" in tab()) is not None)
B2 = dict(url="http://127.0.0.1:18113", user="", kind="deluge", name="", **{"pass": "deluge"})
req("/settings/add-client", dict(B2, **{"pass": "nope"})); T("Deluge: wrong password", until(lambda: "login was refused" in tab()) is not None)
req("/settings/add-client", B2); T("Deluge: the missing Label plugin is explained", until(lambda: "Label plugin" in text(tab()) and "Nothing was saved" in tab(), 40) is not None)
de("auth.login", "deluge")
if not de("web.connected"): de("web.connect", de("web.get_hosts")[0][0])
de("core.enable_plugin", "Label"); de("core.set_config", dict(download_location="/downloads/de", move_completed=False))
req("/settings/add-client", B2); T("Deluge: added", until(lambda: "deluge works" in tab(), 40) is not None)
T("both connected, with free space", until(lambda: tab().count(">connected<") == 2 and tab().count(" free</span>") == 2, 40) is not None)
T("no password shown", "demo-only" not in tab())

# grabbing: the first tracker goes to Transmission, a feed of the same site to Deluge
req("/settings/add", dict(pick="other", name="demo", url="https://localhost:9443", days=9, token="demo-token")); until(lambda: "demo works" in req("/settings?tab=indexers")[2])
req("/settings/add", dict(pick="torznab", name="feed", url="https://localhost:9443/1/", days="", token="feed-key")); until(lambda: "feed works" in req("/settings?tab=indexers")[2])
P1 = dict(url="https://localhost:9443", token="", poll_min=1, days=9, client="transmission", enabled="1"); P2 = dict(url="https://localhost:9443/1", token="", poll_min=1, days=5, client="deluge", enabled="1")
F = dict(min_gb=0, max_gb=15, max_per_day=0, must="", never="", freeleech_only="1", days=9, extra_h=0, ratio="1.0", rule="either")
req("/settings/tracker/demo", dict(P1, enabled="1")); req("/settings/tracker/feed", P2); T("a downloader for each tracker", [t["client"] for t in cfg()["trackers"]] == ["transmission", "deluge"])
req("/filters/demo", dict(F, must="ToTr")); req("/filters/feed", dict(F, must="ToDe"))
L = dict(min_free_gb=1, max_upload_30d_gb=0, cap_30d_gb=0, stuck_h=24)
req("/settings/app", dict(L, grab="1")); T("trackers watched", until(lambda: len(st()["seen"]) == 2, 40) is not None)
a = release_("One.ToTr"); b = release_("Two.ToDe"); put("complete", a); put("de", b)
T("grabbed into Transmission", (x := until(lambda: grabbed("One.ToTr"), 75)) is not None, f"{x}s")
T("grabbed into Deluge", (x := until(lambda: grabbed("Two.ToDe"), 75)) is not None, f"{x}s")
held = lambda: {k["name"]: k for k in tr("torrent-get", fields=["name", "labels", "hashString", "status", "leftUntilDone", "uploadLimited", "uploadLimit"])["torrents"]}
KEYS = ["name", "label", "state", "is_finished", "total_uploaded", "max_upload_speed"]
heldd = lambda: {k["name"]: k for k in de("core.get_torrents_status", {}, KEYS).values()}
T("Transmission has it, labelled", held().get(a + ".bin", {}).get("labels") == ["transfusarr-demo"], held())
T("Deluge has it, labelled", heldd().get(b + ".bin", {}).get("label") == "transfusarr-feed", heldd())
T("both seeding", until(lambda: held()[a + ".bin"]["leftUntilDone"] == 0 and heldd()[b + ".bin"]["is_finished"], 40) is not None)
T("the page shows both", until(lambda: f"{a}.bin" in req("/torrents")[2] and f"{b}.bin" in req("/torrents")[2] and text(req("/torrents")[2]).count("seeding") >= 2, 30) is not None)

# the answer to an add gets lost
LOSE.update(tr=1, de=1); g = release_("Five.ToTr"); k5 = release_("Six.ToDe"); put("complete", g); put("de", k5)
T("grabbed although Transmission's answer was lost", until(lambda: grabbed("Five.ToTr"), 75) is not None and LOSE["tr"] == 0 and held().get(g + ".bin", {}).get("labels") == ["transfusarr-demo"], held().get(g + ".bin"))
T("grabbed although Deluge's answer was lost", until(lambda: grabbed("Six.ToDe"), 75) is not None and LOSE["de"] == 0 and heldd().get(k5 + ".bin", {}).get("label") == "transfusarr-feed", heldd().get(k5 + ".bin"))

# somebody else's torrents
c = release_("Three.Other"); d = release_("Four.Other"); C64 = lambda i: base64.b64encode(torrent(i)).decode()
tr("torrent-add", metainfo=C64(c), paused=True); de("core.add_torrent_file", "x.torrent", C64(d), dict(add_paused=True)); time.sleep(11)
T("others' torrents stay invisible", f"{c}.bin" not in req("/torrents")[2] and f"{d}.bin" not in req("/torrents")[2])
req("/releases/grab", dict(tracker="demo", id=c)); T("and are not taken over: Transmission", until(lambda: "already has this torrent" in req("/logs")[2], 25) is not None and held()[c + ".bin"]["labels"] == [])

# the upload brake: 25 MB... so little is uploaded here that the counter is set by hand
def day_up(gb):
    sp.run(["systemctl", "stop", "vdemo"]); v = st(); v["days"] = [dict(day=int(time.time() // 86400), up=int(gb * (1 << 30)))]; open(D + "state.json", "w").write(json.dumps(v))
    sp.run(sys.argv[2:], check=True); time.sleep(3)
req("/settings/app", dict(L, max_upload_30d_gb=100, cap_30d_gb=110)); day_up(101)
T("brake on in both", until(lambda: held()[a + ".bin"]["uploadLimited"] and heldd()[b + ".bin"]["max_upload_speed"] > 0, 30) is not None, (held()[a + ".bin"]["uploadLimit"], heldd()[b + ".bin"]["max_upload_speed"]))
T("others not slowed", not held()[c + ".bin"]["uploadLimited"] and heldd()[d + ".bin"]["max_upload_speed"] == -1)
day_up(1); T("brake off in both", until(lambda: not held()[a + ".bin"]["uploadLimited"] and heldd()[b + ".bin"]["max_upload_speed"] == -1, 30) is not None)

# each uploads its torrent to the other, which meets the ratio rule
req("/settings/app", dict(L, remove="1")); de("core.add_torrent_file", "x.torrent", C64(a), {}); tr("torrent-add", metainfo=C64(b))
gone = lambda n: any(x["name"] == n + ".bin" for x in st()["done"])
T("Transmission: done, removed with its file", (x := until(lambda: gone(a), 90)) is not None and a + ".bin" not in held() and not os.path.exists(f"{DL}/complete/{a}.bin"), f"{x}s")
T("Deluge: done, removed with its file", (x := until(lambda: gone(b), 90)) is not None and b + ".bin" not in heldd() and not os.path.exists(f"{DL}/de/{b}.bin"), f"{x}s")
T("others' torrents are still there", c + ".bin" in held() and d + ".bin" in heldd() and b + ".bin" in held() and a + ".bin" in heldd())
T("health", sp.run([D + "../transfusarr", "health"], cwd=D, capture_output=True, text=True).returncode == 0)
print(sp.run(["systemctl", "show", "vdemo", "-p", "MemoryPeak"], capture_output=True, text=True).stdout.strip())
