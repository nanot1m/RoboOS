from character import Character,period,reaction
assert [period(h) for h in [0,5,6,10,11,17,18,22,23]]==[3,3,0,0,1,1,2,2,3]
for text,expected in [('Ура, я справился!',1),('Как устроена Земля?',2),('Спасибо тебе!',3),('Ничего себе!',4),('Мне грустно, спасибо, что слушаешь',5),('Не получилось',5),('Я не рад',0),('Два плюс два',0)]:
 assert reaction(text)==expected
class Dev:
 def sendall(self,b):self.last=b
c=Character()
dev=Dev()
ui=dict(voice=0,busy=True,motionLevel=1)
hands=dict(conversation=True,speakingNow=False)
c.respond('Спасибо!',2)
c.sync(dev,ui,hands,False,4)
assert dev.last.endswith(b'311\n')
ui['busy']=False
c.sync(dev,ui,hands,False,47)
assert not ui['feeling']
c.respond('Ура!',50)
c.sync(dev,ui,hands,True,51)
assert not ui['feeling'] and c.previous is None

# A short typed answer must reserve playback before the first audio packet.
import dialogue as d
import base64
class Playback:
 def sendall(self,packet):
  assert d.ui['voice']==4 and not d.ui['busy']
d.started=d.time.monotonic()
d.ui.update(busy=True,muted=False,voice=0)
d.out.put((d.revision,dict(text='Спасибо',reply='Пожалуйста!',audio=base64.b64encode(bytes(320)))))
from unittest.mock import patch
with patch.object(d.life,"talk") as talk:
 d.poll(Playback())
 talk.assert_called_once()
assert d.character.feeling==3
d.cancel(True)
assert not d.character.feeling
