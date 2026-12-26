"""One local detector. Only the paired controller may supply images."""
import dialogue,handsfree,discovery,threading
from life import life
import local_controls as levels
from petcat import visits,flag
from album import album
import json
from gestures import Gestures,labels
import base64, os, socket, ssl, subprocess, time, sys, panel
from pathlib import Path

from presence import Presence
from spatial import focus
os.chdir(Path(__file__).resolve().parent.parent)
ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.maximum_version=ssl.TLSVersion.TLSv1_2
ctx.set_ciphers('PSK-AES128-GCM-SHA256:PSK-AES256-GCM-SHA384:ECDHE-PSK-AES128-CBC-SHA256')
key=bytes.fromhex(Path('work/pair.key').read_text())
ctx.set_psk_server_callback(lambda name:key if name=='RoboOS' else b'')
server=socket.socket()
server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
server.bind(('',43821))
server.listen(2)
server.settimeout(.4)
presence=Presence()
gestures=Gestures()
greeted={}
def process(raw,result):
    now=time.monotonic()
    data=json.loads(result)
    faces=data['faces']
    xy=focus.choose(faces,now)
    msg=presence.step(xy,now)
    cat=visits.step(data,now,time.strftime('%F'),time.strftime('%H:%M'))
    if cat and not presence.present:
        msg='B'+cat[1:]
        if not panel.info['paused']:album.consider(visits.visit_id,data,raw,now)
    action=gestures.step(data['hands'],faces,now)
    name=panel.profiles.step(raw,faces,now)
    if action:
        panel.info.update(gesture=labels[action],gestureAt=now)
    elif name and now-greeted.get(name,-1000)>180 and now-presence.greeted<12:
        action='K';greeted[name]=now
    if now-panel.info.get('gestureAt',0)>4:panel.info['gesture']=''
    life.observe(now,presence.present,visits.visit_id if cat and not presence.present else None,action)
    panel.info.update(point=xy,count=len(faces))
    return msg+'|'+action if action else msg
def log(*a):print(time.strftime('%H:%M:%S'),*a,flush=True)
def connect():
    conn,_=server.accept()
    conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    conn.settimeout(4)
    return ctx.wrap_socket(conn,server_side=True)
settings=levels.Settings()
def exchange(f,target):
    command='?' if target is None else '%d %d'%target
    f.write(('V'+command+'\n').encode())
    line=f.readline(20)
    if not line.startswith(b'V'):raise ValueError('level reply')
    volume,brightness=map(int,line[1:].split())
    if not (0<=volume<=100 and 0<=brightness<=100):raise ValueError('level range')
    return volume,brightness

def publish():
    current=dict(zip(levels.KEYS,settings.current),canUndo=settings.previous is not None)
    panel.info.update(current)
    return current

def adjust(f,initial=False):
    send=lambda target:exchange(f,target)
    if initial:
        settings.apply(None,send,initial=True)
        publish()
    while not panel.levels.empty():
        sent,key,value,result=panel.levels.get_nowait()
        if time.monotonic()-sent<3:
            settings.execute((key,value),send)
            result.put_nowait(publish())

def control(f,text):
    if panel.info['paused']:return 'Управление на паузе.',0
    reply=settings.execute(levels.parse(text),lambda target:exchange(f,target))
    publish()
    return reply,settings.current[0]

def run(dev,vision):
    source='Wi-Fi'
    log('attached',source)
    f=dev.makefile('rwb',buffering=0)
    adjust(f,True)
    visits.suspend()
    dialogue.cancel()
    life.reset()
    focus.reset()
    dialogue.character.previous=None
    dialogue.capture.reset()
    handsfree.reset()
    n=0
    last=None
    next_frame=0
    started=time.monotonic()
    while True:
        t=time.monotonic()
        adjust(f)
        while not panel.actions.empty():
            sent,cmd=panel.actions.get_nowait()
            if time.monotonic()-sent<3:
                if cmd=='search':
                    if focus.mode and focus.available and not panel.info['paused']:dev.sendall(b'u')
                    continue
                if cmd in ('petcat-on','petcat-off'):
                    if cmd=='petcat-on':flag.touch()
                    else:flag.unlink(missing_ok=True)
                    life.news=0
                    visits.configure(cmd=='petcat-on')
                    continue
                life.block=t+90
                handsfree.command(cmd)
                if cmd in 'XYC':continue
                if cmd in 'ZP':
                    dialogue.cancel();dialogue.capture.discard=True
                if cmd=='L':dialogue.ui.update(heard='',answer='',voiceError='')
                f.write(cmd.encode())
        dialogue.poll(dev,handsfree.ui['conversation'] and not panel.info['paused'],
                      lambda text:control(f,text),settings.current[0])
        handsfree.step(dev,panel.info['paused'])
        dialogue.character.sync(dev,dialogue.ui,handsfree.ui,panel.info['paused'],t)
        life.sync(dev,t,panel.info,dialogue.ui,handsfree.ui,settings.current,dialogue.submit)
        # Prioritize the start/end of speech over the next camera frame.
        urgent=handsfree.playing or handsfree.ui['speakingNow'] or dialogue.ui['busy']
        if dialogue.ui['voice']==4 and handsfree.playing:next_frame=t+.75
        quick=urgent and t<next_frame
        if not quick:next_frame=t+(1 if urgent else .65)
        f.write(b'G' if quick else b'F')
        header=f.readline(48)
        if header.startswith(b'NO'):
            visits.suspend()
            focus.reset()
            panel.profiles.command('cancel','')
            panel.info.update(time=time.monotonic(),paused=True,face=False,point=None,gesture='')
            if last!='pause':log('camera paused or unavailable')
            last='pause'
            time.sleep(.5)
            continue
        if not header.startswith((b'J',b'A')):raise ValueError('frame header')
        fields=header[1:].split()
        length=int(fields[0])
        extra=running=0
        if header.startswith(b'J') and len(fields)>=4:
            panel.info['resting']=len(fields)<7 or bool(int(fields[6]))
            if len(fields)==9:focus.packet(int(fields[8]),time.monotonic())
            if len(fields) in (8,9):
                count,method=divmod(int(fields[7]),10)
                panel.info.update(savedNetworks=count,autoFound=bool(method),discoveryMethod={1:"UDP",2:"Bonjour"}.get(method,""))
            if len(fields) in (6,7,8,9):
                extra,running=map(int,fields[4:6])
                if extra<0 or extra>8000:raise ValueError('wake size')
            phase,level,muted=map(int,fields[1:4])
            if phase==1 and dialogue.ui['voice']!=1:dialogue.cancel()
            if phase==0 and dialogue.ui['voice']==3 and dialogue.ui['busy']:dialogue.cancel()
            dialogue.ui.update(voice=phase,level=level,muted=bool(muted))
            if phase==7:dialogue.ui['voiceError']='Микрофон недоступен или запись слишком короткая.'
        if header.startswith(b'A'):
            if not 0<=length<=8000 or len(fields)!=4:raise ValueError('audio size')
        elif not (quick and length==0) and not 200<length<=150000:raise ValueError('size')
        raw=bytearray()
        while len(raw)<length:
            chunk=f.read(length-len(raw))
            if not chunk:raise EOFError()
            raw.extend(chunk)
        if header.startswith(b'A'):
            panel.info.update(time=time.monotonic(),paused=False,point=None,gesture='')
            visits.suspend()
            focus.reset()
            dialogue.capture.accept(fields,raw,dev)
            del raw
            time.sleep(.055)
            continue
        audio=bytearray()
        while len(audio)<extra:
            chunk=f.read(extra-len(audio))
            if not chunk:raise EOFError()
            audio.extend(chunk)
        handsfree.accept(audio,running)
        if quick and not length:
            time.sleep(max(.005,.072-(time.monotonic()-t)))
            continue
        if dialogue.capture.id is not None:dialogue.capture.reset()
        if raw[:2]!=b'\xff\xd8':raise ValueError('JPEG')
        scan=visits.enabled and visits.absent is not None and time.monotonic()-visits.absent>=6
        vision.stdin.write((b'?' if scan else b'')+base64.b64encode(raw)+b'\n')
        vision.stdin.flush()
        result=vision.stdout.readline().strip()
        if not result:raise RuntimeError('Vision stopped')
        if result==b'error':raise ValueError('Vision decode')
        msg=process(raw,result)
        f.write((msg+'\n').encode())
        n+=1
        panel.info.update(fps=round(n/max(.01,time.monotonic()-started),1),frames=n,face=presence.present,time=time.monotonic(),paused=False)
        if n==1 or n%150==0 or presence.present!=last:
            log(source,'frames',n,'fps',round(n/max(.01,time.monotonic()-started),1),'face',presence.present,'event',msg[0])
            last=presence.present
        time.sleep(max(.01,(.12 if handsfree.sent or presence.present else .32)-(time.monotonic()-t)))
if __name__=='__main__':
    dialogue.start()
    handsfree.start()
    threading.Thread(target=discovery.serve,args=(key,panel.info),daemon=True).start()
    panel.start()
    vision=subprocess.Popen(['work/vision'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        while True:
            try:
                with connect() as dev:run(dev,vision)
            except TimeoutError:pass
            except (ValueError,OSError,EOFError) as e:
                log(type(e).__name__,str(e)[:70])
                time.sleep(.6)
    finally:vision.terminate()
