import handsfree as h
import dialogue as d
from wakewords import parse
for name in ['Робо!', 'Привет, Робо', 'Эй, Роба.']:
 assert parse(name,False)==('call','')
assert parse('Робо, расскажи шутку!',False)==('ask','расскажи шутку')
for t in ['Робот', 'Говорили о Робо','Сколько времени?', 'Проба','Робототехника']:
 assert parse(t,False) is None
for t in ['хватит','Робо, хватит','Стоп!','До свидания']:
 assert parse(t,True)[0]=='stop'
class Dev:
 sent=[]
 def sendall(self,b):self.last=b;self.sent.append(b)
dev=Dev()
h.ui.update(wakeReady=True,wakeEnabled=True)
d.ui['engine']='ready'
h.step(dev,False)
assert dev.last==b'Y'
for k in range(10):
 h.events.put((h.generation,False,('call','') if not k else ('ask',str(k))))
 h.step(dev,False)
 assert h.ui['conversation'] and dev.last==b'X'
 d.jobs.get_nowait();d.ui.update(busy=False,voice=5)
 h.step(dev,False)
 assert h.sent and dev.last==b'C'
 epoch=h.generation
 if k==1:
  dev.sent.clear()
  for _ in range(2):
   h.events.put((epoch,True,None))
   h.step(dev,False)
  assert dev.sent.count(b'Z')==1
 d.ui['voice']=0;h.resumeAt=0;h.step(dev,False)
 assert dev.last==b'C'
 assert (epoch==h.generation)==(k==1)
h.events.put((h.generation,False,('stop','')))
h.step(dev,False)
assert not h.ui['conversation']
h.command('C');h.deadline=0;h.step(dev,False)
assert not h.ui['conversation']
h.step(dev,True)
assert not h.sent
print('10 turns, cooldown, stop, timeout and privacy passed')
assert parse('Боба, хватит!',True)==('stop','')
assert parse('Пожалуйста, расскажи, хватит ли нам времени?',True)[0]=='ask'
for phrase in ('Да','ДА!','Да, верно.'):
 assert d.answer_motion(phrase)=='+'
for phrase in ('Нет','Нет.','нет, неверно'):
 assert d.answer_motion(phrase)=='-'
for phrase in ('Давай','Нету','Да нет','Да, нет','«Да»','Я сказал нет','Да и нет','Не знаю'):
 assert not d.answer_motion(phrase)
