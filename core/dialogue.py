"""One private speech worker with cancellable, bounded turns."""
from pathlib import Path
if __package__:from .life import life
else:from life import life
import audioop,re
if __package__:from .character import Character
else:from character import Character
if __package__:from .petcat import visits
else:from petcat import visits
if __package__:from .memory import Memory,intent
else:from memory import Memory,intent
memory=Memory(Path(__file__).resolve().parents[1]/'work'/'memory.json')
if __package__:from .astra import cloud,conversation
else:from astra import cloud,conversation
character=Character()
import base64,json,queue,select,subprocess,threading,time
jobs=queue.Queue(2)
out=queue.Queue()
worker=None
revision=0
last=0
started=0
history=[]
ui={'engine':'loading','busy':False,'voice':0,'level':0,'heard':'','answer':'','voiceError':'','muted':False}
motion_file=Path('work/answer-motion')
def motion_level():
    try:value=motion_file.read_text().strip()
    except OSError:return 1
    return int(value) if value in ('0','1','2') else 1
ui['motionLevel']=motion_level()
def read(timeout):
    if not select.select([worker.stdout],[],[],timeout)[0]:raise TimeoutError()
    v=worker.stdout.readline()
    if not v:raise EOFError()
    return v
def service():
    global worker
    while True:
        try:
            ui['engine']='loading'
            worker=subprocess.Popen(['work/speech/bin/python','-u','core/speech.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            if read(90).strip()!=b'READY':raise ValueError()
            ui['engine']='ready'
            while True:
                ticket,payload=jobs.get()
                if ticket!=revision:continue
                def transact(message):
                    worker.stdin.write(json.dumps(message).encode()+b'\n')
                    worker.stdin.flush()
                    return json.loads(read(44))
                result=conversation(cloud,payload,transact,lambda:ticket!=revision)
                if ticket==revision:out.put((ticket,result))
                del payload,result
        except Exception:
            if worker and worker.poll() is None:worker.kill();worker.wait()
            ui['engine']='error'
            if ui['busy']:out.put((revision,{'error':'engine'}))
            time.sleep(6)
def start():threading.Thread(target=service,daemon=True).start()
def cancel(clear=False):
    global revision
    revision+=1
    ui.update(busy=False,voice=0,level=0,voiceError='')
    character.reset()
    if clear:
        history.clear();cloud.history.clear()
        ui.update(heard='',answer='')
def submit(**payload):
    global revision,started
    if ui['busy'] or jobs.full():return False
    revision+=1
    started=time.monotonic()
    ui.update(busy=True,voiceError='',heard='',answer='')
    jobs.put_nowait((revision,dict(payload,history=history[:],petcat=visits.state(),notes=memory.snapshot())))
    return True
def answer_motion(reply):
    # Only an explicit opening answer counts. Ignore quoted words and "да нет".
    match=re.match(r"^\s*(да|нет)(?=$|[.,!?:…—–-])",reply,re.I)
    if not match or re.match(r"^\s*да[, ]+нет\b",reply,re.I):return ''
    return '+' if match[1].lower()=='да' else '-'

reference=None
def poll(dev,duplex=False,control=None,volume=60):
    global reference
    global last
    now=time.monotonic()
    if last and now-last>900 and not ui['busy']:
        history.clear();cloud.history.clear();ui.update(heard='',answer='');last=0
    if ui['busy'] and now-started>49:
        cancel();ui['voiceError']='Ответ занял слишком много времени';dev.sendall(b'Z')
    if out.empty():return
    ticket,result=out.get_nowait()
    if ticket!=revision:return
    if result.get('error'):
        ui['busy']=False
        ui['voiceError']=cloud.error if result.get('error')=='astra' else 'Не удалось подготовить ответ. Попробуй ещё раз.'
        dev.sendall(b'Z');return
    if result.get('settingRequest') or result.get('memoryRequest'):
        text=result['text']
        if result.get('memoryRequest'):
            request=intent(text)
            reply=memory.answer(request,history)
            if request[0]=='forget':cloud.history.clear();text='Забыть запись'
        else:reply,volume=control(text)
        if volume and not ui['muted']:
            jobs.put_nowait((ticket,dict(say=reply,heard=text)))
            return
        result=dict(text=text,reply=reply,audio='',settingReply=True)
    last=now
    text=result['text'];reply=result['reply']
    character.respond(text,now)
    ui.update(heard=text,answer=reply)
    if text and not result.get('settingReply'):
        life.talk(now)
        history.extend([dict(role='user',content=text),dict(role='assistant',content=reply)])
        del history[:-8]
        if result.get('remote'):
            cloud.history.extend(history[-2:])
            del cloud.history[:-8]
    audio=audioop.lin2adpcm(base64.b64decode(result['audio']),2,None)[0]
    if ui['muted'] or not volume or not audio:
        ui['busy']=False
        dev.sendall(b'Z')
    else:
        ui.update(voice=4,busy=False)
        if duplex:
            reference=audioop.adpcm2lin(audio,2,None)[0]
            dev.sendall(b'C')
        mode='D' if duplex else 'B'
        gesture=answer_motion(reply)*ui['motionLevel'] if text else ''
        dev.sendall(f'{mode}{len(audio)}{gesture}\n'.encode())
        for i in range(0,len(audio),4096):dev.sendall(audio[i:i+4096])

class Capture:
    def __init__(self):
        self.vad=None
        self.reset()
    def reset(self):
        self.id=None
        self.data=bytearray()
        self.decoder=None
        self.asked=False
        self.checked=0
        self.discard=False
    def accept(self,fields,raw,dev):
        done,level,session=map(int,fields[1:])
        if self.id!=session:
            self.reset()
            self.id=session
            cancel()
            ui.update(heard='',answer='')
        if self.discard:return
        pcm,self.decoder=audioop.adpcm2lin(raw,2,self.decoder)
        self.data.extend(pcm)
        if len(self.data)>384000:
            self.reset()
            raise ValueError('voice size')
        ui.update(voice=3 if done else 1,level=level)
        if done:
            if not submit(pcm=base64.b64encode(self.data).decode()):dev.sendall(b'Z')
            self.reset()
        elif not self.asked and len(self.data)-self.checked>=9600:
            self.checked=len(self.data)
            if not self.vad or self.vad.poll() is not None:
                self.vad=subprocess.Popen(['work/speech/bin/python','-u','core/vad.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            self.vad.stdin.write(base64.b64encode(self.data)+b'\n')
            self.vad.stdin.flush()
            if select.select([self.vad.stdout],[],[],1.5)[0]:
                if self.vad.stdout.readline().strip()==b'1':
                    dev.sendall(b'E')
                    self.asked=True
            else:
                self.vad.kill();self.vad.wait()
capture=Capture()
