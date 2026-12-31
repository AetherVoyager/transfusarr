"""End-to-end checks against demo.py, matrix.py and irc.py. Expects Transfusarr on 127.0.0.1:17475 as the systemd unit "vdemo"."""
import json,re,subprocess as sp,sys,time,urllib.request as r,urllib.error as e,urllib.parse as up,ssl,os
B='http://127.0.0.1:17475'; D='/var/tmp/vdemo/data/'
class N(r.HTTPRedirectHandler):
    def redirect_request(s,*a,**k): return None
O=r.build_opener(N); jar=''
def req(p,d=None,cookie=None,**h):
    q=r.Request(B+p,up.urlencode(d).encode() if d is not None else None,h)
    if d is not None and 'Origin' not in h: q.add_header('Origin',B)
    c=jar if cookie is None else cookie
    if c: q.add_header('Cookie',c)
    try: a=O.open(q,timeout=20)
    except e.HTTPError as x: a=x
    return a.status,a.headers,a.read().decode(errors='replace')
def text(h): return re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',h.split('<main')[-1]))
def until(f,s=20):
    t=time.time()
    while time.time()-t<s:
        if f(): return round(time.time()-t,1)
        time.sleep(.25)
def T(n,ok,x=''): print('ok  ' if ok else 'FAIL',n,x)
def st(): return json.load(open(D+'state.json'))
def ctl(p): 
    c=ssl._create_unverified_context(); return r.urlopen('https://localhost:9443/ctl/release?'+up.urlencode(p),context=c).read()
room=lambda p,**k: r.urlopen('http://127.0.0.1:19000/ctl/'+p+'?'+up.urlencode(k)).read()
code=re.findall(r'setup code: (\w+)',sp.run(['journalctl','-u','vdemo','-o','cat','--no-pager'],capture_output=True,text=True).stdout)[-1]
W='demo-only-pass'
# the door
for p in ('/','/settings','/logs','/torrent/x/remove'): s,h,_=req(p); T('closed '+p,s==303 and h['Location']=='/setup')
s,h,_=req('/settings/app',{'grab':'1'}); T('closed post',s==303 and not os.path.exists(D+'config.json'))
s,_,b=req('/setup',dict(code='wrong',user='demo',**{'pass':W,'again':W})); T('wrong setup code',s==403 and 'not the setup code' in b)
s,_,b=req('/setup',dict(code=code,user='demo',**{'pass':'short','again':'short'})); T('weak password',s==403 and '10 characters' in b)
s,_,_=req('/setup',dict(code=code,user='demo',**{'pass':W,'again':W}),Origin='https://evil.example'); T('foreign form',s==403)
t=time.time(); s,h,_=req('/setup',dict(code=code,user='demo',**{'pass':W,'again':W})); c=h['Set-Cookie']; T('setup',s==303 and 'HttpOnly' in c and 'SameSite=Lax' in c and 'Secure' not in c,f'{time.time()-t:.2f}s')
jar=c.split(';')[0]
s,_,_=req('/setup'); T('setup page gone',s==303)
s,_,_=req('/setup',dict(code=code,user='evil',**{'pass':W,'again':W}),cookie='x=y'); T('no second setup',s==303 and json.load(open(D+'account.json'))['user']=='demo')
a=open(D+'account.json').read(); T('only hashes saved',W not in a and jar.split('=')[1] not in a and oct(os.stat(D+'account.json').st_mode)[-3:],oct(os.stat(D+'account.json').st_mode)[-3:])
s,h,b=req('/'); T('dashboard',s==200 and 'Finish setting up' in b,h['Content-Security-Policy'][:40])
s,_,_=req('/',cookie='transfusarr='+'a'*64); T('made-up cookie',s==303)
s,h,_=req('/login',dict(user='demo',**{'pass':W}),cookie='x=y',Origin='https://127.0.0.1:17475'); T('https cookie is Secure','Secure' in (h['Set-Cookie'] or ''))
j2=h['Set-Cookie'].split(';')[0]
s,h,_=req('/account',{'old':'nope','pass':'another-pass-1','again':'another-pass-1'}); T('change needs old password',s==200 and True)
s,h,_=req('/account',{'old':W,'pass':'another-pass-1','again':'another-pass-1'}); T('password changed',s==303); jar=h['Set-Cookie'].split(';')[0]
T('others signed out',req('/',cookie=j2)[0]==303 and req('/')[0]==200)
req('/account',{'old':'another-pass-1','pass':W,'again':W}); 
s,h,_=req('/login',dict(user='demo',**{'pass':W}),cookie='x=y'); jar=h['Set-Cookie'].split(';')[0]
# settings
cl=lambda:json.load(open(D+'config.json')).get('clients',[]) if os.path.exists(D+'config.json') else []
Q=dict(kind='qbittorrent',url='http://127.0.0.1:18080',user='demo',name='')
req('/settings/add-client',dict(Q,**{'pass':'wrong'})); T('downloader with a wrong login is not added',until(lambda:'login was refused' in req('/settings?tab=client')[2]) is not None and not cl())
req('/settings/add-client',dict(Q,**{'pass':'demo-only'})); T('downloader added after its test',until(lambda:'qbittorrent works' in req('/settings?tab=client')[2]) is not None and [c['name'] for c in cl()]==['qbittorrent'])
req('/settings/add-client',dict(Q,**{'pass':'demo-only'})); T('the same name twice is refused',until(lambda:'already a downloader called' in req('/settings?tab=client')[2]) is not None and len(cl())==1)
T('bad address','own network' in req('/settings/client/qbittorrent',dict(url='http://box.example.org',user='x',**{'pass':'y'}))[2])
T('client saved',req('/settings/client/qbittorrent',dict(url='http://127.0.0.1:18080',user='demo',**{'pass':'demo-only'}))[0]==303)
A=dict(pick='other',name='demo',url='https://localhost:9443',days=0)
req('/settings/add',dict(A,token='nope')); T('tracker with a wrong key is not added',until(lambda:'demo failed: tracker' in req('/settings?tab=indexers')[2]) is not None and not json.load(open(D+'config.json'))['trackers'])
req('/settings/add',dict(A,token='demo-token')); T('tracker added after its test',until(lambda:'demo works' in req('/settings?tab=indexers')[2]) is not None and [t['name'] for t in json.load(open(D+'config.json'))['trackers']]==['demo'])
U=dict(url='https://localhost:9443',token='',poll_min=1,enabled='1')
T('switching on without days is explained','required seeding days' in req('/settings/tracker/demo',U)[2] and not json.load(open(D+'config.json'))['trackers'][0]['enabled'])
T('days and switch are saved together',req('/settings/tracker/demo',dict(U,days=9))[0]==303 and [(t['days'],t['enabled']) for t in json.load(open(D+'config.json'))['trackers']]==[(9,True)] and "name='days' type='number' value='9'" in req('/settings?tab=indexers')[2])
req('/settings/tracker/demo',dict(url='https://localhost:9443',token='',poll_min=1)); T('days stay when not sent',json.load(open(D+'config.json'))['trackers'][0]['days']==9)
F=dict(min_gb=0,max_gb=15,max_per_day=20,must='',never='CAM',freeleech_only='1',days=7,extra_h=12,ratio='2.0',rule='days'); T('filter saved',req('/filters/demo',F)[0]==303)
req('/settings/test-tracker/demo',dict(url='https://localhost:9443',token='',poll_min=1)); T('empty key keeps the saved one',until(lambda:'demo works' in req('/settings?tab=indexers')[2]) is not None)
req('/settings/test-tracker/demo',dict(url='https://localhost:9443',token='wrong token',poll_min=1)); T('wrong token is not saved',until(lambda:'demo failed: the API key has invalid' in req('/settings?tab=indexers')[2]) is not None and json.load(open(D+'config.json'))['trackers'][0]['token']=='demo-token')
req('/settings/test-tracker/demo',dict(url='https://localhost:9443',token='demo-token',poll_min=1)); T('working token is saved',until(lambda:'demo works' in req('/settings?tab=indexers')[2]) is not None and json.load(open(D+'config.json'))['trackers'][0]['token']=='demo-token')
T('tracker on',req('/settings/tracker/demo',dict(url='https://localhost:9443',token='demo-token',poll_min=1,enabled='1'))[0]==303)
req('/settings/app',dict(grab='1',min_free_gb=40,max_upload_30d_gb=225,cap_30d_gb=250,stuck_h=24))
req('/settings/test-client/qbittorrent',dict(url='http://127.0.0.1:18080',user='demo2',**{'pass':'demo-only'})); T('wrong login is not saved',until(lambda:'Nothing was saved' in req('/settings?tab=client')[2]) is not None and cl()[0]['user']=='demo')
req('/settings/test-client/qbittorrent',dict(url='http://127.0.0.1:18080',user='demo',**{'pass':'demo-only'})); T('client test',until(lambda:'qbittorrent works' in req('/settings?tab=client')[2]) is not None)
req('/settings/test-tracker/demo',dict(url='https://localhost:9443',token='demo-token',poll_min=1,enabled='1')); T('tracker test',until(lambda:'demo works' in req('/settings?tab=indexers')[2]) is not None)
T('secrets never shown',not any(x in req(p)[2] for p in('/settings?tab=client','/settings?tab=indexers','/logs','/settings?tab=account') for x in('demo-only','demo-token')))
T('numbers from qBittorrent',until(lambda:'412.0 GB free' in req('/')[2],70) is not None)
T('others\' torrents hidden','Not.Ours' not in req('/torrents')[2] and 'Sintel' in req('/torrents')[2])
# never the last seeder
req('/settings/app',dict(grab='1',remove='1',min_free_gb=40,max_upload_30d_gb=225,cap_30d_gb=250,stuck_h=24))
T('the only seeder waits',until(lambda:'waiting for another seeder' in req('/torrents')[2] and 'no other seeder is known' in req('/logs')[2],25) is not None); time.sleep(12)
T('and is not removed','Big.Buck' in req('/torrents')[2] and not any(d['name'].startswith('Big.Buck') for d in st()['done']))
r.urlopen('https://localhost:9443/ctl/seeders',context=ssl._create_unverified_context()).read()
T('removed once someone else seeds',(x:=until(lambda:any(d['name'].startswith('Big.Buck') for d in st()['done']),25)) is not None,f'{x}s')
T('others are kept','Sintel' in req('/torrents')[2])
req('/settings/app',dict(grab='1',min_free_gb=40,max_upload_30d_gb=225,cap_30d_gb=250,stuck_h=24))
# announces
T('empty room form is explained','first fill in' in req('/settings/signin/demo',{})[2])
M=dict(homeserver='http://127.0.0.1:19000',room='#demo:test',sender='@bot:test',label='Demo')
req('/settings/signin/demo',M); T('code shown for the first settings',until(lambda:'ABCD-EFGH' in req('/settings?tab=announce')[2],15) is not None); room('decline')
T('declined sign-in is explained',until(lambda:'sign-in was declined' in req('/settings?tab=announce')[2],15) is not None); lost=0
for k in range(4):
    req('/settings/signin/demo',dict(M,label=f'Demo{k}')); seen=until(lambda:'ABCD-EFGH' in req('/settings?tab=announce')[2],15) is not None; time.sleep(4)
    lost+=not(seen and 'ABCD-EFGH' in req('/settings?tab=announce')[2]); room('decline'); until(lambda:'sign-in was declined' in req('/settings?tab=announce')[2],15)
T('connecting with edited settings keeps the code',lost==0,lost)
req('/settings/signin/demo',M); T('code shown',until(lambda:'ABCD-EFGH' in req('/settings?tab=announce')[2],15) is not None); room('approve')
T('listening',until(lambda:'>listening<' in req('/')[2],25) is not None)
i=ctl(dict(name='Agent.327.2017.2160p.WEB-DL.HEVC',gb=4.4)).decode().strip('"')
room('say',**{'from':'@bot:test','body':f'[Demo] [NEW] someone has uploaded Agent.327.2017.2160p.WEB-DL.HEVC grab it now! [Category: Movie] [Type: WEB-DL] [Size: 4.4 GiB] [Freeleech: 100%] [Link: https://localhost:9443/torrents/{i}]'})
T('announce grabbed',(x:=until(lambda:'Agent.327' in str(st()['grabs']),15)) is not None,f'{x}s')
T('sign-in saved for its tracker',os.path.exists(D+'matrix-demo.json'))
req('/settings/signout/demo',{}); T('sign-out deletes it',until(lambda:not os.path.exists(D+'matrix-demo.json'),40) is not None)
# IRC
irc=lambda p,**k: json.loads(r.urlopen('http://127.0.0.1:16698/'+p+'?'+up.urlencode(k)).read())
I=dict(server='localhost',port=16697,channel='#members',nick='demo-bot',enabled='1'); I['from']='Announcer'; IP='/settings/irc/demo'
on=lambda:'>listening<' in (req('/settings?tab=announce')[2].split('demo on IRC')+[''])[1].split('</details>')[0]
T('IRC nick with a line break is refused','may not contain' in req(IP,dict(I,nick='a\r\nQUIT'))[2])
req(IP,dict(I,**{'pass':'wrong-pass'})); T('wrong IRC password is explained',until(lambda:'refused the login' in req('/settings?tab=announce')[2] or 'need to be signed in' in req('/settings?tab=announce')[2],25) is not None and not on())
T('IRC password must be typed again for another server','IRC password' in req(IP,dict(I,server='other.example'))[2])
req(IP,dict(I,server='127.0.0.1',**{'pass':'irc-pass'})); T('a certificate for another name is refused',until(lambda:'no secure connection' in req('/settings?tab=announce')[2],25) is not None)
req(IP,dict(I,**{'pass':'irc-pass'})); T('IRC signed in and joined',(x:=until(on,25)) is not None,f'{x}s')
T('answers a ping','PONG :demo-bot' in irc('log'))
T('IRC password never shown',not any('irc-pass' in req(p)[2] for p in('/settings?tab=announce','/logs')))
i=ctl(dict(name='Charge.2022.2160p.WEB-DL.HEVC',gb=3.3)).decode().strip('"')
irc('say',**{'from':'someone','to':'#members','body':f'fake https://localhost:9443/torrents/{i}'}); time.sleep(1.5); T('others in the channel are ignored',i not in str(st()['seen'][0]['ids']))
irc('say',**{'from':'announcer','to':'#members','body':f'[Movies] Charge [https://localhost:9443/torrents/{i}] [3.3 GiB]'}); T('IRC announce grabbed',(x:=until(lambda:'Charge.2022' in str(st()['grabs']),15)) is not None,f'{x}s')
ctl(dict(name='Wing.It.2023.1080p.WEB.H264',gb=1.3)); irc('say',**{'from':'Announcer','to':'#members','body':'Wing It is here, grab it now!'}); T('announce without a number checks the list',(x:=until(lambda:'Wing.It' in str(st()['grabs']),32)) is not None,f'{x}s')
irc('kill'); T('IRC drop is noticed',until(lambda:not on(),10) is not None); T('IRC comes back',(x:=until(on,30)) is not None,f'{x}s')
req(IP,dict(I,channel='#gated',invite='Gate let-me-in 123')); T('asks for an invite, then joins',(x:=until(lambda:on() and 'PRIVMSG Gate :let-me-in 123' in irc('log'),25)) is not None,f'{x}s')
req(IP,dict(I,channel='#gated',enabled='')); T('IRC off',until(lambda:'QUIT' in irc('log') and not on(),10) is not None)
ctl(dict(name='Glass.Half.2015.1080p.WEB.H264',gb=.9,free='0'))
G=dict(pick='torznab',name='feed',url='https://localhost:9443/1/',days='')
req('/settings/add',dict(G,token='nope')); T('feed with a wrong key is not added',until(lambda:'feed failed: the feed refused' in req('/settings?tab=indexers')[2]) is not None)
req('/settings/add',dict(G,token='feed-key')); T('feed added, days taken from it',until(lambda:'feed works' in req('/settings?tab=indexers')[2]) is not None and [(t['days'],t['enabled']) for t in json.load(open(D+'config.json'))['trackers'] if t['name']=='feed']==[(5,True)])
ids=lambda:[i for x in st()['seen'] if x['tracker']=='feed' for i in x['ids']]
T('feed watched',until(lambda:ids(),25) is not None)
if ids(): req('/releases/grab',dict(tracker='feed',id=ids()[0]))
T('release grabbed from the feed',until(lambda:any(g['tracker']=='feed' and g['live'] for g in st()['grabs']),20) is not None)
T('feed key never shown','feed-key' not in req('/settings?tab=indexers')[2]+req('/logs')[2])
L=req('/settings?tab=indexers')[2]; T('trackers are listed with their state',all(x in L for x in("id='t-demo'","id='t-feed'",'>working<','checked','https://localhost:9443')))
L=req('/settings?tab=client')[2]; T('qBittorrent is listed with its state','>connected<' in L and 'torrents from Transfusarr' in L and '127.0.0.1:18080' in L)
# a second downloader that is down
c=json.load(open(D+'config.json')); c['clients'].append(dict(name='dead',kind='transmission',url='http://127.0.0.1:9',user='',**{'pass':''})); open(D+'config.json','w').write(json.dumps(c))
T('a dead downloader is reported',until(lambda:'dead: Transmission: no connection' in req('/')[2],25) is not None)
i=ctl(dict(name='Spring.2019.1080p.WEB.H264',gb=1.1)); T('and does not stop the other one',until(lambda:'Spring.2019' in str(st()['grabs']),75) is not None and 'Sintel' in req('/torrents')[2])
T('the page tells where a torrent is','<span>qbittorrent</span>' in req('/torrents')[2])
T('a downloader in use cannot be removed','first choose another' in req('/settings/client/qbittorrent/remove',{})[2])
T('an unused one can',req('/settings/client/dead/remove',{})[0]==303 and [c['name'] for c in cl()]==['qbittorrent'])
req('/settings/tracker/feed/remove',{}); T('tracker removed',"id='t-feed'" not in req('/settings?tab=indexers')[2] and [t['name'] for t in json.load(open(D+'config.json'))['trackers']]==['demo'])
T('unknown tracker cannot be removed','no such tracker' in req('/settings/tracker/nope/remove',{})[2])
s,h,_=req('/logout',{}); T('sign out',s==303 and req('/')[0]==303)
print(sp.run(['systemctl','show','vdemo','-p','MemoryPeak'],capture_output=True,text=True).stdout.strip(), sp.run("ps -o rss= -p $(systemctl show -p MainPID --value vdemo)",shell=True,capture_output=True,text=True).stdout.strip(),'KB')
for k in range(5): s,_,b=req('/login',dict(user='demo',**{'pass':'bad-password'}),cookie='x=y')
s,_,b=req('/login',dict(user='demo',**{'pass':W}),cookie='x=y'); T('locked after 5 tries',s==429 and 'Wait' in b)
