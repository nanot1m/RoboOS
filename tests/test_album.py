from album import Album
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as d:
    root=Path(d)/'photos'
    a=Album(root)
    def frame(score,t=0,visit=1,**kw):
        data=dict(faces=[],hands=[],cat=[0,0,score])
        data.update(kw)
        a.consider(visit,data,b'\xff\xd8'+bytes([score]),t)
    frame(90,faces=[[1,2]])
    frame(90,hands=[[1,2]])
    frame(50)
    assert not a.files()
    frame(70)
    name,=a.files()
    frame(80,4)
    frame(65,5)
    frame(99,11)
    assert a.file(name)[-1]==80 and len(a.files())==1
    assert (root/name).stat().st_mode&0o777==0o600
    a.file(name,remove=True)
    frame(95,8)
    assert not a.files()
    frame(81,80,2)
    a.toggle(False)
    assert not Album(root).enabled
    frame(90,200,3)
    assert len(a.files())==1
    a.toggle(True)
    assert Album(root).enabled
    for bad in ('../secret','a.jpg','/etc/passwd'):
        try:a.file(bad)
        except FileNotFoundError:pass
        else:raise AssertionError()
