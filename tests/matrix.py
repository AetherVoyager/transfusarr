# stand-in Matrix server for tests: device sign-in, tokens that expire, one room
import json,time,threading,urllib.parse as up
from http.server import *
S=dict(approved=False,declined=False,tok=0,batch=0,ev=[],polls=0,refresh=0,log=[])
C=threading.Condition()
B='http://127.0.0.1:19000'
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def out(s,c,o):
        b=json.dumps(o).encode(); s.send_response(c); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def ok(s): 
        good=s.headers.get('Authorization')==f"Bearer at{S['tok']}"
        if not good: s.out(401,{'errcode':'M_UNKNOWN_TOKEN'})
        return good
    def do_GET(s):
        u=up.urlparse(s.path); q=dict(up.parse_qsl(u.query))
        if u.path.endswith('auth_metadata'): return s.out(200,dict(issuer=B,token_endpoint=B+'/token',registration_endpoint=B+'/reg',device_authorization_endpoint=B+'/device'))
        if u.path=='/ctl/approve': S['approved']=True; return s.out(200,{})
        if u.path=='/ctl/decline': S['declined']=True; return s.out(200,{})
        if u.path=='/ctl/kill': S['tok']+=100; return s.out(200,{})
        if u.path=='/ctl/say':
            with C: S['ev'].append(dict(type='m.room.message',sender=q['from'],event_id='$'+str(time.time()),origin_server_ts=int(time.time()*1000),content=dict(msgtype='m.text',body=q['body']))); C.notify_all()
            return s.out(200,{})
        if u.path=='/ctl/state': return s.out(200,{k:S[k] for k in('polls','refresh','tok','log')})
        if not s.ok(): return
        if u.path.endswith('whoami'): return s.out(200,{'user_id':'@me:test'})
        if u.path.endswith('/sync'):
            f=json.loads(q['filter']); assert f['room']['rooms']==['!room:test'],f
            n=int(q.get('since','s-1')[1:]) 
            if n<0: return s.out(200,dict(next_batch=f"s{len(S['ev'])}",rooms=dict(join={'!room:test':dict(timeline=dict(events=S['ev'][-1:]))})))
            with C: C.wait_for(lambda:len(S['ev'])>n,timeout=min(int(q['timeout'])/1000,30))
            e=S['ev'][n:]; r=dict(next_batch=f"s{len(S['ev'])}")
            if e: r['rooms']=dict(join={'!room:test':dict(timeline=dict(events=e,limited=False),state=dict(events=[]))})
            return s.out(200,r)
        s.out(404,{})
    def do_POST(s):
        b=s.rfile.read(int(s.headers.get('Content-Length',0))).decode(); u=up.urlparse(s.path); q=dict(up.parse_qsl(b)) if 'form' in s.headers.get('Content-Type','') else {}
        if u.path=='/reg': S['log'].append(json.loads(b)['client_name']); return s.out(201,{'client_id':'cid'})
        if u.path=='/device': S['declined']=False; S['log'].append(q['scope'][:30]); return s.out(200,dict(device_code='dc',user_code='ABCD-EFGH',verification_uri=B+'/link',verification_uri_complete=B+'/link?code=ABCD',expires_in=300,interval=1))
        if u.path=='/token':
            if q['grant_type']=='refresh_token':
                if q['refresh_token']!='rt' or q['client_id']!='cid': return s.out(400,{'error':'invalid_grant'})
                S['refresh']+=1
            else:
                S['polls']+=1
                if S['declined']: return s.out(400,{'error':'access_denied'})
                if not S['approved']: return s.out(400,{'error':'authorization_pending'})
            S['tok']+=1; return s.out(200,dict(access_token=f"at{S['tok']}",refresh_token='rt',expires_in=90,token_type='Bearer'))
        if not s.ok(): return
        if '/join/' in u.path: S['log'].append('join '+up.unquote(u.path.split('/join/')[1])); return s.out(200,{'room_id':'!room:test'})
        s.out(404,{})
ThreadingHTTPServer(('127.0.0.1',19000),H).serve_forever()
