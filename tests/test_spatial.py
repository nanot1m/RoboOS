from spatial import Focus
from pathlib import Path
from tempfile import TemporaryDirectory
with TemporaryDirectory() as root:
    f=Focus(Path(root)/'mode')
    a,b=[-30,0,77,80],[40,0,50,45]
    assert not f.call(0)
    assert f.choose([a,b],0)==a[:2]
    assert f.choose([b,a],1)==a[:2]
    f.packet(2,2)
    assert f.call(2)==b'O'
    assert f.choose([a,b],2.1)==b[:2]
    f.mode=2
    assert f.call(2.4)==b'o'
    assert f.call(5)==b'u'
    f.mode=0
    assert not f.call(5.1)
    f.reset()
    assert f.point is None and not f.available
print('Spatial OK')
