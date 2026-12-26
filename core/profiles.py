import os,json,struct,subprocess,base64,time,math,threading,select
from pathlib import Path
def unpack(v):
    return struct.unpack('<128f',base64.b64decode(v))
def score(a,b):return sum(x*y for x,y in zip(a,b))
class Profiles:
    def __init__(self,path='work/profiles.json'):
        self.lock=threading.RLock()
        self.path=Path(path)
        self.saved=json.loads(self.path.read_text()) if self.path.is_file() else {}
        self.proc=None
        self.pending=self.match=self.candidate=''
        self.samples=[]
        self.until=self.last=self.hits=0
        self.notice=''
    def save(self):
        tmp=self.path.with_suffix('.tmp')
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(fd,'w') as f:json.dump(self.saved,f)
        tmp.replace(self.path)
    def cancel(self):
        self.pending=self.match=self.candidate=self.notice=''
        self.hits=0
        self.samples=[]
    def command(self,action,name):
        with self.lock:
            self.cancel()
            if action=='learn' and name and name not in self.saved and len(self.saved)<20:
                self.pending=name
                self.until=time.monotonic()+25
                self.notice='Посмотри в камеру. В кадре должен быть один человек.'
            if action=='delete' and name in self.saved:
                del self.saved[name];self.save()
    def state(self):
        with self.lock:
            if self.pending and time.monotonic()>self.until:
                self.cancel();self.notice='Не хватило образцов. Подойди ближе и попробуй снова.'
            return dict(names=list(self.saved),learning=self.pending,person=self.match,notice=self.notice)
    def extract(self,raw):
        if not self.proc or self.proc.poll() is not None:
            self.proc=subprocess.Popen(['work/faces/bin/python','core/features.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.proc.stdin.write(base64.b64encode(raw)+b'\n')
        self.proc.stdin.flush()
        if not select.select([self.proc.stdout],[],[],1.5)[0]:
            self.proc.kill();self.proc.wait();return None
        line=self.proc.stdout.readline().strip()
        return line.decode() if len(line)==684 else None
    def step(self,raw,faces,now):
        with self.lock:
            self.state()
            if not self.pending and not self.saved:return ''
            if len(faces)!=1 or faces[0][2]<48:
                self.match=self.candidate=''
                self.hits=0
                if self.pending:
                    self.samples=[]
                    self.notice='Подойди ближе. Нужен один человек в кадре.'
                return ''
            if now-self.last<(.35 if self.pending else .8):return self.match
            self.last=now
            try:v=self.extract(raw)
            except (OSError,ValueError):v=None
            if not v:
                self.match=self.candidate='';self.hits=0
                if self.pending:self.notice='Повернись к камере и добавь света.'
                return ''
            a=unpack(v)
            if self.pending:
                if self.samples and score(a,unpack(self.samples[0]))<.48:self.samples=[]
                self.samples.append(v)
                self.notice=f'Получено образцов: {len(self.samples)} из 5'
                if len(self.samples)==5:
                    name=self.pending
                    self.saved[name]=self.samples[:];self.save();self.cancel()
                    self.notice='Знакомство сохранено на Mac'
                return ''
            results=sorted(((sum(score(a,unpack(b)) for b in vs)/len(vs),name) for name,vs in self.saved.items()),reverse=True)
            best,name=results[0]
            if best<.53 or (len(results)>1 and best-results[1][0]<.09):name=''
            self.hits=self.hits+1 if name==self.candidate else 1
            self.candidate=name
            self.match=name if self.hits>=2 else ''
            return self.match
