"""Integration test on a paired RoboOS 0.8.2 with the local panel running."""
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import json
base='http://127.0.0.1:43822'
def send(key,value):
    req=Request(f'{base}/level/{key}/{value}',data=b'',headers={'Origin':base})
    with urlopen(req, timeout=6) as f:return json.load(f)
with urlopen(base+'/state') as f:state=json.load(f)
for key in ('brightness','volume'):
    value=state[key]
    assert 0<=value<=100 and send(key,value)[key]==value
for key,value in [('volume',101),('brightness',-1),('speaker',15),('brightness','NaN')]:
    try:send(key,value)
    except HTTPError as e:assert e.code==400
    else:raise AssertionError()
