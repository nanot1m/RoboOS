"""Hands-free state survives browser reloads; duplex playback returns echo-cancelled microphone packets."""
import audioop,base64,json,queue,select,subprocess,threading,time
from pathlib import Path
import dialogue
from spatial import focus
disabled=Path('work/wake-disabled')
ui={'wakeEnabled':not disabled.exists(),'conversation':False,'wakeMic':False,'wakeReady':False,'speakingNow':False}
jobs=queue.Queue(7)
events=queue.Queue()
generation=0
deadline=0
resumeAt=0
sent=False
interrupted=False
playing=False
def worker():
    while True:
        proc=None
        try:
            proc=subprocess.Popen(['work/speech/bin/python','-u','core/wake_asr.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            if proc.stdout.readline().strip()!=b'READY':raise EOFError()
            ui['wakeReady']=True
            while True:
                epoch,active,pcm=jobs.get()
                if epoch!=generation:continue
                proc.stdin.write(f'{epoch} {int(active)} '.encode()+base64.b64encode(pcm)+b'\n')
                proc.stdin.flush()
                del pcm
                if not select.select([proc.stdout],[],[],12)[0]:raise TimeoutError()
                talking,result=json.loads(proc.stdout.readline())
                if epoch==generation:events.put((epoch,talking,result))
        except Exception:
            ui['wakeReady']=False
            if proc and proc.poll() is None:proc.kill();proc.wait()
            time.sleep(3)
def start():threading.Thread(target=worker,daemon=True).start()
def flush():
    global generation
    generation+=1
    ui['speakingNow']=False
def reset(delay=.55):
    global deadline,resumeAt,playing,interrupted
    playing=interrupted=False
    dialogue.reference=None
    flush()
    deadline=0;resumeAt=time.monotonic()+delay
    ui.update(conversation=False,wakeMic=False)
def command(c):
    global deadline,resumeAt
    if c=='X':
        disabled.touch();ui['wakeEnabled']=False
    if c=='Y':
        disabled.unlink(missing_ok=True);ui['wakeEnabled']=True
    if c=='C':
        reset(0);ui['conversation']=True;deadline=time.monotonic()+18
    elif c in 'ZPXqLsd':reset()
def accept(raw,running):
    ui['wakeMic']=bool(running and sent)
    if not raw or not running or not sent:return
    if len(raw)%800 or len(raw)>8000:raise ValueError('wake frame')
    decoded=b''.join(audioop.adpcm2lin(raw[i:i+800],2,None)[0] for i in range(0,len(raw),800))
    if not (playing or ui['conversation'] or dialogue.ui['voice'] or dialogue.ui['busy'] or dialogue.ui['muted']):
        now=time.monotonic()
        for i in range(0,len(decoded),3200):
            block=decoded[i:i+3200]
            dialogue.life.sound(now-(len(decoded)-i-len(block))/32000,
                                audioop.rms(audioop.bias(block,2,-audioop.avg(block,2)),2))
    try:jobs.put_nowait((generation,3 if playing and dialogue.ui['voice'] else ui['conversation'],decoded))
    except queue.Full:flush()
def step(dev,paused):
    global sent,deadline,resumeAt,playing,interrupted
    now=time.monotonic()
    du=dialogue.ui
    active=ui['conversation']
    previous=playing
    playing=active and du['voice'] in (4,5,6)
    # Keep the recognition buffer across a voice interruption, discard the tail after a normal reply.
    if playing and not previous:
        interrupted=False
        flush()
        if dialogue.reference:
            try:jobs.put_nowait((generation,2,dialogue.reference))
            except queue.Full:flush()
            dialogue.reference=None
    if previous and not playing and not interrupted:
        flush()
    if paused or du['muted'] or not ui['wakeReady'] or du['engine']!='ready':
        if active or sent:reset()
    elif du['busy'] or du['voice']:
        resumeAt=now if playing or interrupted else now+.12
        if active:deadline=resumeAt+18
    elif active and now>=deadline:
        reset()
    eligible=(not paused and not du['muted'] and ui['wakeReady'] and du['engine']=='ready'
              and not du['busy'] and (playing or not du['voice']) and now>=resumeAt)
    while not events.empty():
        epoch,talking,result=events.get_nowait()
        if epoch!=generation or not eligible or not sent:continue
        ui['speakingNow']=talking
        if talking and ui['conversation']:deadline=now+18
        if playing and not interrupted and (talking or result):
            dev.sendall(b'Z')
            interrupted=True
        if not result:continue
        kind,text=result
        if kind=='stop':
            if focus.available:dev.sendall(b'e')
            reset(1);eligible=False
            break
        if kind=='call':ok=dialogue.submit(say='Да, слушаю!')
        else:ok=dialogue.submit(text=text)
        if ok:
            if not active and not playing and du.get('motionLevel',0):
                turn=focus.call(now)
                if turn:dev.sendall(turn)
            ui['conversation']=True
            deadline=now+18
            resumeAt=now if playing or interrupted else now+.12
            eligible=False
            break
    want=eligible and (ui['wakeEnabled'] or ui['conversation'])
    if want:dev.sendall(b'C' if ui['conversation'] else b'Y')
    elif sent:
        dev.sendall(b'X');flush();ui['wakeMic']=False
    sent=want
