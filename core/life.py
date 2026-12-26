"""Small local companion model. Only preferences and counters survive restart."""
import json, random, threading, time
from pathlib import Path

class Life:
    def __init__(self,path):
        self.path=path
        self.lock=threading.RLock()
        self.data=dict(mode=1,returns=0,visits=0,talks=0)
        try:
            saved=json.loads(path.read_text())
            for key in self.data:
                n=saved.get(key)
                if type(n)==int and 0<=n<=(2 if key=='mode' else 10**9):self.data[key]=n
        except (ValueError,OSError,AttributeError):pass
        self.energy,self.warmth,self.curiosity,self.social=72.,50.,48.,20.
        self.last=self.last_frame=self.since=self.away=None
        self.event=self.until=self.next=self.sent=self.block=self.sound_after=0
        self.floor=250
        self.peak=None
        self.visit=None
        self.news=self.break_at=self.welcome=0
        self.view={}
        self.previous=None
        self.error=False

    def save(self,key,value=None):
        with self.lock:
            self.data[key]=self.data[key]+1 if value is None else value
            tmp=self.path.with_suffix('.tmp')
            try:
                tmp.write_text(json.dumps(self.data))
                tmp.chmod(0o600)
                tmp.replace(self.path)
                self.error=False
            except OSError:self.error=True

    def state(self):
        with self.lock:return dict(self.view,**self.data,error=self.error)

    def reset(self):
        self.since=self.away=self.last_frame=None
        self.news=self.welcome=self.event=self.until=self.next=0
        self.previous=self.peak=None

    def talk(self,now):
        self.save('talks')
        self.social=0
        self.warmth=min(100,self.warmth+8)
        self.block=now+90

    def observe(self,t,face,visit,gesture):
        if self.last_frame is not None and t-self.last_frame>10:self.reset()
        self.last_frame=t
        if gesture:self.block=t+90
        if face:
            if self.since is None:
                if self.away is not None and t-self.away>=30:
                    self.save('returns')
                    self.welcome=t+24
                self.since=t
                self.break_at=t+7200
            self.away=None
        else:
            self.since=None
            self.welcome=0
            if self.away is None:self.away=t
            if visit is not None and visit!=self.visit:
                self.visit=visit
                self.save('visits')
                self.news=t+14400
                self.warmth=min(100,self.warmth+12)

    def animate(self,t,kind):
        self.event=kind
        self.until=t+3.6
        self.next=t+random.uniform(22,52)+(100-self.curiosity)*.4
        self.curiosity=max(0,self.curiosity-18)

    def sound(self,t,rms):
        # A single loud block followed by quiet. Never interpret audio as a command.
        if self.peak is not None:
            if t-self.peak<.65 and rms<self.floor*2 and t>=self.sound_after:
                self.animate(t,4)
                self.sound_after=t+100
            self.peak=None
        elif rms>max(1700,5*self.floor):self.peak=t
        self.floor=.94*self.floor+.06*max(90,min(2000,rms))

    def step(self,t,hour,idle,can_speak,submit):
        dt=0 if self.last is None else min(5,t-self.last)
        self.last=t
        present=self.since is not None
        day=9<=hour<21
        target=22 if not day else 94 if not present else 78-min(48,(t-self.since)/210)
        self.energy+=(target-self.energy)*dt/300
        bond=min(18,self.data['talks']*.4+self.data['returns']*.7+self.data['visits']*.5)
        self.warmth+=(35+bond+20*present+22*(self.welcome>t)-self.warmth)*dt/45
        self.social=min(100,self.social+dt/90)
        self.curiosity=min(100,self.curiosity+dt/3)
        if not idle or not self.data['mode']:
            self.until=0
            self.peak=None
        elif self.welcome>t:
            self.animate(t,3)
            self.welcome=0
            self.warmth=min(100,self.warmth+14)
        elif not self.next:self.next=t+12
        elif t>=self.next:
            kind=5 if self.energy<40 else random.choice([1,2,3] if present else [1,2])
            self.animate(t,kind)
        if (idle and can_speak and self.data['mode']==2 and day and present
                and t-self.since>=15 and t>=max(self.block,self.sent+5400 if self.sent else 0)):
            news=self.news>t and t-self.since<120
            if news or (t>=self.break_at and self.social>=50):
                phrase='Кажется, ко мне заглядывала Кошка!' if news else 'Давно сидим вместе. Может, сделаем перерыв?'
                if submit(say=phrase):
                    self.sent=t
                    if news:self.news=0
                    else:self.break_at=t+7200
        kind=self.event if t<self.until else 0
        mood='Сонный' if self.energy<40 else 'Рад встрече' if self.warmth>66 else 'Любопытный' if self.curiosity>75 else 'Скучает' if self.social>75 else 'Спокойный'
        self.view=dict(energy=round(self.energy),warmth=round(self.warmth),curiosity=round(self.curiosity),
                       social=round(self.social),mood=mood,action=['','Смотрю влево','Смотрю вправо','Улыбаюсь','Прислушиваюсь','Задумался'][kind])
        return kind

    def sync(self,dev,t,info,du,hf,levels,submit):
        if info['paused']:
            self.reset()
            return
        busy=du['busy'] or du['voice'] or hf['conversation'] or hf['speakingNow']
        if busy:self.block=t+90
        idle=not (busy or du['muted'] or info.get('resting',True)) and t-info['time']<3
        speak=(info.get('count')==1 and du['engine']=='ready' and levels and levels[0]>0
               and levels not in ((30,45),(20,18)) and hf['wakeMic'])
        kind=self.step(t,time.localtime().tm_hour,idle,speak,submit)
        mode=self.data['mode'] if idle else 0
        key=(kind,mode)
        if key!=self.previous or t>=getattr(self,'renew',0):
            dev.sendall(f'I{round(self.energy):03}{round(self.warmth):03}{kind}{mode}\n'.encode())
            self.previous=key
            self.renew=t+8

life=Life(Path(__file__).resolve().parents[1]/'work'/'life.json')
