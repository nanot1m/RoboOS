import os,tempfile,struct,base64,time
from core.gestures import classify,Gestures
from core.profiles import Profiles
def hand(x,mask):
    h=[[x,160],[x-24,112],[x-36,110]]
    for dx,k in zip((-18,-6,6,18),mask):
        h.extend([[x+dx,112],[x+dx,91],[x+dx,54 if k else 127]])
    return h
assert classify([hand(100,'')],[])==''
assert classify([hand(100,[1,1,1,1])],[])=='S'
v=hand(100,[1,1,0,0]);v[5][0]-=15;assert classify([v],[])=='V'
g=Gestures()
assert [g.step([hand(x,[1]*4)],[],t) for x,t in [(50,0),(90,.3),(130,.6)]]==['','','W']
for code,y in [('+',40),('-',190)]:
 h=hand(100,[0]*4);h[2][1]=y
 assert classify([h],[])==code
with tempfile.TemporaryDirectory() as d:
 p=Profiles(d+'/a.json')
 def vector(i):
    return base64.b64encode(struct.pack('<128f',*([0.]*i+[1.]+[0.]*(127-i)))).decode()
 p.extract=lambda raw:vector(raw)
 face=[[0,0,65,56]]
 p.command('learn','Demo')
 t=time.monotonic()
 for i in range(5):p.step(0,face,t+i)
 assert p.state()['names']==['Demo']
 assert not p.step(0,face,t+5)
 assert p.step(0,face,t+6)=='Demo'
 assert not p.step(1,face,t+7)
 assert not p.step(0,face*2,t+8)
 p.command('delete','Demo')
 assert not Profiles(d+'/a.json').saved
g=Gestures()
assert [g.step([hand(120,[1]*4)],[],t) for t in (0,.25,.5)]==['','','S']
h=hand(100,[1,0,0,0]);h[5]=[12,92];assert classify([h],[])=='>'
h[5]=[162,119];h[3]=[157,169];h[0]=[155,210];h[4]=[156,146]
for k in (8,11,14):h[k]=h[k-1]
assert classify([h],[[0,0,65,68]])=='Q'
a,b=hand(75,[1]*4),hand(175,[1]*4)
a[2]=[120,120];b[2]=[126,120];a[5]=[120,55];b[5]=[126,55]
assert classify([a,b],[])=='H'
