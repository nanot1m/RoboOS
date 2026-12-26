from life import Life
from tempfile import TemporaryDirectory
from pathlib import Path

with TemporaryDirectory() as root:
    path=Path(root)/'life.json'
    l=Life(path)
    said=[]
    def submit(say):
        said.append(say)
        return True
    for t in range(50):
        l.observe(t,False,4 if t>8 else None,False)
        l.step(t,12,True,True,submit)
    for t in range(50,80):
        l.observe(t,True,None,False)
        kind=l.step(t,12,True,True,submit)
        if t==50:assert kind==3
    assert not said and l.data['returns']==l.data['visits']==1
    l.save('mode',2)
    for hour,idle,speak in [(22,True,True),(12,False,True),(12,True,False)]:
        l.step(81,hour,idle,speak,submit)
        assert not said
    l.step(82,12,True,True,submit)
    assert len(said)==1 and 'Кошка' in said[0]
    l.sound(90,4000)
    l.sound(90.1,100)
    assert l.step(91,12,True,True,submit)==4
    assert not l.step(92,12,False,True,submit)
    for t in range(93,7300):
        l.step(t,12,True,True,submit)
    assert len(said)==2 and 'перерыв' in said[1]
    l.talk(7301)
    assert Life(path).data==dict(mode=2,returns=1,visits=1,talks=1)
    l.reset()
    assert not l.news and l.since is None
print('Life OK')
