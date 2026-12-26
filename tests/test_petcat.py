from petcat import Visits,report
v=Visits()
def step(t,cat=None,face=False):
 return v.step(dict(faces=[[0,0]] if face else [],cat=cat),t,'day','12:00')
cat=[15,-19,63]
for t in range(10):assert not step(t,cat)
assert not v.count
v.enabled=True
for t in range(10,17):assert not step(t,[15,-19,48])
assert not step(17,cat)
assert not step(18,cat)
assert step(19,cat)=='T15 -19'
assert v.count==1 and v.visible
assert not step(20,cat,True)
assert not v.visible
for t in range(21,31):step(t,cat)
assert v.count==1
step(40)
for t in range(91,94):step(t,cat)
assert v.count==2
step(100)
assert '2 раза' in report('Кошка приходила?',v.state())
assert report('Почему кошка мурлычет?',v.state()) is None
v.step({'faces':[]},101,'tomorrow','00:01')
assert not v.count
