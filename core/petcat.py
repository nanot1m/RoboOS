"""One-cat household. Visit counters only. Image storage is handled separately."""
from pathlib import Path
import re,time

class Visits:
    def __init__(self,enabled=False):
        self.configure(enabled)
    def configure(self,enabled):
        self.enabled=enabled
        self.day=''
        self.count=0
        self.at=''
        self.last=-1e9
        self.suspend()
    def suspend(self):
        self.absent=None
        self.visible=False
        self.error=False
        self.prev=-1e9
        self.hits=0
        self.xy=None
    def state(self):
        return dict(petcatEnabled=self.enabled,petcatSeen=self.visible,petcatCount=self.count,
                    petcatLast=self.at,petcatError=self.error)
    def step(self,data,now,day,clock):
        if self.day!=day:
            self.day=day
            self.count=0
            self.at=''
            self.last=-1e9
        if not self.enabled or data['faces']:
            self.suspend()
            return
        if self.absent is None:self.absent=now
        self.error=data.get('animalError',False)
        cat=data.get('cat')
        if not cat or cat[2]<60 or now-self.absent<6:
            self.hits=0
            if now-self.prev>1.5:self.visible=False
            return
        x,y=cat[:2]
        if now-self.prev>2 or not self.xy or max(abs(x-self.xy[0]),abs(y-self.xy[1]))>45:
            self.hits=0
            self.xy=x,y
        self.prev=now
        self.hits+=1
        self.xy=tuple((a+b)/2 for a,b in zip(self.xy,(x,y)))
        if self.hits<3:return
        if now-self.last>=60:
            self.count+=1
            self.visit_id=now
        self.last=now
        self.visible=True
        self.at=clock
        return 'T%d %d'%tuple(round(n) for n in self.xy)

def report(text,state):
    s=' '.join(re.findall('[а-яё]+',text.lower()))
    if not re.search(r'\b(кошк[ауи])\b',s):return
    if not re.search(r'\b(видел|приходила|заходила|была|появлялась|замечал|визитов|видишь)\b',s):return
    if not state.get('petcatEnabled'):return 'Наблюдение за кошкой выключено.'
    if state.get('petcatError'):return 'Сейчас не получается распознать кошку.'
    if state.get('petcatSeen'):return 'Похоже, кошка сейчас в кадре.'
    count=state.get('petcatCount',0)
    if not count:return 'Сегодня за время наблюдения я пока не заметил кошку.'
    word='раза' if count%10 in (2,3,4) and count%100 not in (12,13,14) else 'раз'
    return f"Сегодня я заметил кошку {count} {word}. Последний раз в {state['petcatLast']}."

flag=Path('work/petcat-enabled')
visits=Visits(flag.exists())
