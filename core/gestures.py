from math import dist
from collections import deque
labels={'S':'Стоп','W':'Привет','+':'Одобрение','-':'Не нравится','Q':'Тихий режим','V':'Подмигивание','<':'Взгляд влево','>':'Взгляд вправо','H':'Сердечко'}
def valid(h,*keys):
    return len(h)==15 and all(h[i] for i in keys)
def classify(hands,faces):
    if len(hands)==2 and all(valid(h,2,5,0) for h in hands):
        a,b=hands
        if dist(a[5],b[5])<24 and dist(a[2],b[2])<24 and dist(a[0],b[0])>48 and a[2][1]>a[5][1]+12:return 'H'
    for h in hands:
        if not valid(h,0,2,3,4,5,6,7,8,10,11,13,14):continue
        origin=h[0]
        size=dist(origin,h[6])
        if size<17:continue
        fingers=[dist(h[i],origin)>dist(h[i-1],origin)+.16*size for i in (5,8,11,14)]
        if all(fingers):return 'S'
        if fingers==[1,1,0,0] and dist(h[5],h[8])>.35*size:return 'V'
        if fingers==[1,0,0,0]:
            dx=h[5][0]-h[3][0]
            if abs(dx)>.7*size:return '<' if dx>0 else '>'
            for x,y,w,height in faces:
                if abs(h[5][0]-160-1.6*x)<w*.23 and abs(h[5][1]-120-1.2*y)<height*.36 and h[5][1]<h[3][1]:return 'Q'
        if not any(fingers) and abs(h[2][1]-h[6][1])>.72*size and valid(h,1):
            if h[2][1]<h[1][1]-size*.18:return '+'
            if h[2][1]>h[1][1]+size*.18:return '-'
    return ''
class Gestures:
    def __init__(self):
        self.history=deque(maxlen=9)
        self.previous=''
        self.last=-10
    def step(self,hands,faces,now):
        code=classify(hands,faces)
        self.history.append((now,code,next((h[0][0] for h in hands if valid(h,0)),0)))
        recent=[s for s in self.history if now-s[0]<1.65]
        wave=[x for _,c,x in recent if c=='S']
        if code=='S' and len(wave)>=3 and max(wave)-min(wave)>42:code='W'
        if not any(c for _,c,_ in recent):self.previous=''
        if code and code!=self.previous and now-self.last>1.8:
            if code=='W' or (len(recent)>=2 and recent[-2][1]==code and (code!='S' or (len(wave)>=3 and max(wave)-min(wave)<22))):
                self.previous=code
                self.last=now
                return code
        return ''
