"""Integration test for the paired robot with the Mac service running."""
from urllib.request import Request,urlopen
import json,time
base='http://127.0.0.1:43822'
def state():
    with urlopen(base+'/state') as f:return json.load(f)
def send(c):
    with urlopen(Request(base+'/cmd/'+c,data=b'',headers={'Origin':base})) as f:
        assert f.status==200
def wait_for(predicate):
    deadline=time.monotonic()+6
    while time.monotonic()<deadline:
        if predicate(state()): return
        time.sleep(.15)
    raise AssertionError(state())
assert state()['connected'] and not state()['paused']
before=state()['frames']
try:
    send('P')
    wait_for(lambda s:s['paused'])
    n=state()['frames']
    time.sleep(1)
    assert state()['frames']==n
finally:
    send('U')
wait_for(lambda s:not s['paused'] and s['frames']>before)
