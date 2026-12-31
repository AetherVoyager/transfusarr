"""Stand-in IRC server over TLS (127.0.0.1:16697) for tests: SASL, NickServ, an invite-only channel.

Control over http://127.0.0.1:16698: /say?from=..&to=..&body=.. , /kill , /log . Needs demo.crt and demo.key.
"""
import base64, json, socketserver, ssl, threading, urllib.parse as up
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG, IN, LOCK = [], {}, threading.Lock()


class Irc(socketserver.StreamRequestHandler):
    def put(self, line): self.wfile.write((line + "\r\n").encode())

    def handle(self):
        nick, known, asked, invited = "", False, False, False
        try:
            for raw in self.rfile:
                line = raw.decode().strip(); cmd, _, rest = line.partition(" ")
                LOG.append("AUTHENTICATE *" if cmd == "AUTHENTICATE" and rest != "PLAIN" else line.replace("irc-pass", "*"))
                if cmd == "CAP" and rest.startswith("REQ"): asked = True; self.put(":test CAP * ACK :sasl")
                if cmd == "AUTHENTICATE" and rest == "PLAIN": self.put("AUTHENTICATE +")
                elif cmd == "AUTHENTICATE":
                    known = base64.b64decode(rest) == b"demo-bot\0demo-bot\0irc-pass"
                    self.put(f":test {903 if known else 904} * :sasl")
                if cmd == "NICK": nick = rest
                if (cmd == "USER" and not asked) or (cmd == "CAP" and rest == "END"): self.put(f":test 001 {nick} :welcome"); self.put(f"PING :{nick}")
                if cmd == "PRIVMSG" and rest.startswith("NickServ "): self.put(f":NickServ!s@test NOTICE {nick} :Password incorrect.")
                if cmd == "PRIVMSG" and rest == "Gate :let-me-in 123": invited = True
                if cmd == "JOIN":
                    if rest == "#gated" and not invited: self.put(f":test 473 {nick} {rest} :Cannot join channel (+i)")
                    elif not known and rest == "#members": self.put(f":test 477 {nick} {rest} :You need to be signed in")
                    else:
                        with LOCK: IN[self] = rest
                        self.put(f":{nick}!u@h JOIN {rest}")
                if cmd == "QUIT": return
        except OSError: pass
        finally:
            with LOCK: IN.pop(self, None)


class Ctl(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        u = up.urlparse(self.path); q = dict(up.parse_qsl(u.query))
        with LOCK: here = list(IN.items())
        for h, chan in here:
            if u.path == "/say" and chan == q["to"]: h.put(f":{q['from']}!b@h PRIVMSG {chan} :\x0304{q['body']}\x0f")
            if u.path == "/kill": h.connection.shutdown(2)
        b = json.dumps(LOG).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True

    def get_request(self):
        s, a = super().get_request()
        return CTX.wrap_socket(s, server_side=True), a


CTX = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
CTX.load_cert_chain("demo.crt", "demo.key")
threading.Thread(target=Server(("127.0.0.1", 16697), Irc).serve_forever, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", 16698), Ctl).serve_forever()
