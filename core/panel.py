from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import dialogue,handsfree
from petcat import visits
from album import album
from astra import cloud
import threading,json,time,queue,subprocess,os
from pathlib import Path
from profiles import Profiles
from spatial import focus
from setup_wifi import wizard
import personal
profiles=Profiles()
actions=queue.Queue(10)
levels=queue.Queue(12)
info={'connected':False,'frames':0,'face':False,'time':0,'paused':False}
port=43822
host=f'127.0.0.1:{port}'
alias=f'robo.local:{port}'
class Panel(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,raw,typ):
        self.send_response(200)
        self.send_header('Content-Type',typ)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        # Keep browser storage, OAuth callbacks and all controls on one loopback origin.
        if self.headers.get('Host','').lower()==alias and self.path=='/':
            self.send_response(302)
            self.send_header('Location',f'http://{host}/')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        if self.headers.get('Host')!=host:return self.send_error(403)
        if self.path.startswith('/auth/callback?'):
            cloud.accept(self.path)
            self.send_response(303)
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Location','/#brain')
            self.end_headers()
            return
        if self.path=='/':
            self.respond(Path('simulator/Robo.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/state':
            self.respond(json.dumps(dict(info,**focus.state(),personal=personal.state(),**wizard.state(info['time']),life=dialogue.life.state(),**cloud.state(),memoryVersion=dialogue.memory.version,**album.state(),**visits.state(),**handsfree.ui,**dialogue.ui,**profiles.state(),connected=time.monotonic()-info['time']<4)).encode(),'application/json')
        elif self.path=='/memory':
            mem=dialogue.memory
            self.respond(json.dumps(dict(rows=mem.snapshot(),error=mem.error)).encode(),'application/json')
        elif self.path=='/photos':
            self.respond(json.dumps(album.files()).encode(),'application/json')
        elif self.path.startswith('/photos/'):
            try:data=album.file(self.path[8:].split('?')[0])
            except OSError:return self.send_error(404)
            self.respond(data,'image/jpeg')
        else:self.send_error(404)
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host:return self.send_error(403)
        if self.path.startswith('/personal/'):
            parts=self.path.split('/')
            if len(parts)!=4 or parts[2] not in personal.LABELS or parts[3] not in ('on','off'):
                return self.send_error(404)
            msg=personal.connect(parts[2],parts[3]=='on')
            return self.respond(msg.encode(),'text/plain; charset=utf-8')
        if self.path in ('/wifi/setup','/wifi/forget'):
            wizard.start(self.path=='/wifi/forget')
            return self.respond(b'ok','text/plain')
        if self.path in ('/life/0','/life/1','/life/2'):
            dialogue.life.save('mode',int(self.path[-1]))
            return self.respond(b'ok','text/plain')
        if self.path.startswith('/brain/'):
            action=self.path.split('/')[-1]
            try:
                if action=='login':
                    self.send_response(303)
                    self.send_header('Cache-Control','no-store')
                    self.send_header('Referrer-Policy','no-referrer')
                    self.send_header('Location',cloud.start())
                    self.end_headers()
                    return
                if action=='logout':cloud.logout()
                elif action=='models':cloud.catalog()
                else:cloud.select(action)
            except ValueError:return self.send_error(400)
            except Exception:
                cloud.error='Не удалось обновить подключение. Проверь сеть и повтори вход.'
                return self.send_error(503)
            return self.respond(b'ok','text/plain')
        if self.path in ('/memory/save','/memory/delete'):
            if dialogue.ui['busy']:return self.send_error(409)
            try:
                n=int(self.headers.get('Content-Length',0))
                if not 0<n<=4096:raise ValueError()
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict):raise ValueError()
                uid=data.get('id')
                if uid is not None and not isinstance(uid,str):raise ValueError()
                if self.path=='/memory/delete':
                    dialogue.memory.delete(uid)
                else:
                    if not isinstance(data.get('text'),str):raise ValueError()
                    dialogue.memory.update(data['text'],uid)
                if uid:
                    dialogue.history.clear();cloud.history.clear()
                    dialogue.ui.update(heard='',answer='')
            except ValueError as e:return self.respond(json.dumps(dict(error=str(e) or 'Проверь текст.')).encode(),'application/json')
            except OSError:return self.send_error(500)
            return self.respond(b'{}','application/json')
        if self.path.startswith(('/level/','/preset/')):
            parts=self.path.split('/')
            if len(parts)==3 and parts[1]=='preset' and parts[2] in ('work','evening','default','undo'):
                key,value=parts[2],0
            elif (len(parts)==4 and parts[1]=='level' and parts[2] in ('volume','brightness')
                  and parts[3].isascii() and parts[3].isdigit() and len(parts[3])<=3 and int(parts[3])<=100):
                key,value=parts[2],int(parts[3])
            else:return self.send_error(400)
            if time.monotonic()-info['time']>4 or levels.full():return self.send_error(409)
            result=queue.Queue(1)
            try:levels.put_nowait((time.monotonic(),key,value,result))
            except queue.Full:return self.send_error(409)
            try:reply=result.get(timeout=4)
            except queue.Empty:return self.send_error(504)
            return self.respond(json.dumps(reply).encode(),'application/json')
        if self.path in ('/photos/on','/photos/off'):
            try:album.toggle(self.path.endswith('/on'))
            except OSError:return self.send_error(500)
            return self.respond(b'ok','text/plain')
        if self.path.startswith('/photos/delete/'):
            try:album.file(self.path.removeprefix('/photos/delete/'),remove=True)
            except OSError:return self.send_error(404)
            return self.respond(b'ok','text/plain')
        if self.path in ('/petcat/on','/petcat/off'):
            if time.monotonic()-info['time']>4 or actions.full():return self.send_error(409)
            actions.put_nowait((time.monotonic(),'petcat-'+self.path.split('/')[-1]))
            return self.respond(b'ok','text/plain')
        if self.path in ('/spatial/0','/spatial/1','/spatial/2','/spatial/search'):
            action=self.path.split('/')[-1]
            if action=='search':
                if (not focus.available or not focus.mode or not dialogue.ui['motionLevel'] or
                    info['paused'] or info['face'] or dialogue.ui['muted'] or dialogue.ui['busy']
                    or dialogue.ui['voice'] or time.monotonic()-info['time']>4 or actions.full()):
                    return self.send_error(409)
                actions.put_nowait((time.monotonic(),'search'))
            else:
                try:focus.path.write_text(action)
                except OSError:return self.send_error(500)
                focus.mode=int(action)
                if not focus.mode and focus.available and not actions.full():actions.put_nowait((time.monotonic(),'e'))
            return self.respond(b'ok','text/plain')
        if self.path in ('/motion/0','/motion/1','/motion/2'):
            level=self.path[-1]
            try:dialogue.motion_file.write_text(level)
            except OSError:return self.send_error(500)
            dialogue.ui['motionLevel']=int(level)
            return self.respond(b'ok','text/plain')
        if self.path in ('/motion/yes','/motion/no'):
            level=dialogue.ui['motionLevel']
            if (not level or info['paused'] or time.monotonic()-info['time']>4 or actions.full()
                or dialogue.ui['busy'] or dialogue.ui['voice'] or dialogue.ui['muted']
                or handsfree.ui['conversation']):return self.send_error(409)
            pair='ij' if level==1 else 'kl'
            actions.put_nowait((time.monotonic(),pair[0 if self.path.endswith('yes') else 1]))
            return self.respond(b'ok','text/plain')
        if self.path=='/clear':
            dialogue.cancel(True)
            if not actions.full():actions.put_nowait((time.monotonic(),'Z'))
            return self.respond(b'ok','text/plain')
        if self.path=='/ask':
            try:
                size=int(self.headers.get('Content-Length',0))
                if not 1<=size<=1024:raise ValueError()
                text=self.rfile.read(size).decode().strip()
                if not text or len(text)>350:raise ValueError()
            except ValueError:return self.send_error(400)
            if (info['paused'] or time.monotonic()-info['time']>4 or dialogue.ui['voice']
                or dialogue.ui['engine']!='ready' or not dialogue.submit(text=text)):return self.send_error(409)
            return self.respond(b'ok','text/plain')
        if self.path in ('/learn' ,'/delete','/cancel'):
            try:
                n=int(self.headers.get('Content-Length',0))
                if n<0 or n>240:raise ValueError()
                name=self.rfile.read(n).decode().strip()
                if len(name)>32 or not name.isprintable():raise ValueError()
            except ValueError:return self.send_error(400)
            if self.path=='/learn' and (not name or info['paused'] or time.monotonic()-info['time']>3 or self.headers.get('X-Consent')!='yes'):return self.send_error(409)
            profiles.command(self.path[1:],name)
            self.respond(b'ok','text/plain')
            return
        action=self.path.removeprefix('/cmd/')
        if len(action)!=1 or action not in 'XYCLEZPUqvhsbd012345678':return self.send_error(400)
        if time.monotonic()-info['time']>4 or actions.full():return self.send_error(409)
        if action=='L' and (info['paused'] or dialogue.ui['busy'] or dialogue.ui['voice'] or dialogue.ui['engine']!='ready'):return self.send_error(409)
        actions.put_nowait((time.monotonic(),action))
        self.respond(b'ok','text/plain')
def bonjour(name,address):
    # LocalOnly keeps the alias off the LAN. launchd stops the whole service group.
    while True:
        try:
            subprocess.run(['/usr/bin/dns-sd','-lo','-P',name,'_http._tcp','local.',
                            '80','robo.local.',address],stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        except OSError:return
        time.sleep(10)

def start():
    srv=ThreadingHTTPServer(('127.0.0.1',port),Panel)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    domain=f'gui/{os.getuid()}'
    plist=Path(__file__).with_name('local.roboos.alias.plist').resolve()
    # User-session socket activation, bound exclusively to both loopback addresses.
    try:
        if subprocess.run(['/bin/launchctl','print',domain+'/local.roboos.alias'],
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            subprocess.run(['/bin/launchctl','bootstrap',domain,str(plist)],timeout=6,check=True)
    except (OSError,subprocess.SubprocessError):
        print('Short address unavailable. Direct panel still running.',flush=True)
        return
    for name,address in [('RoboOS','127.0.0.1'),('RoboOS IPv6','::1')]:
        threading.Thread(target=bonjour,args=(name,address),daemon=True).start()
