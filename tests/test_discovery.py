import hmac
import os
import socket
import threading
import time
import discovery

key=os.urandom(32)
body=b'RBQ1'+os.urandom(16)
packet=body+hmac.digest(key,body,'sha256')
assert discovery.valid(key,packet)
assert not discovery.valid(key,packet[:-1])
assert not discovery.valid(os.urandom(32),packet)
assert not discovery.valid(key,packet+b'!')
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:
    probe.bind(('127.0.0.1',0))
    discovery.PORT=probe.getsockname()[1]
info={}
threading.Thread(target=discovery.serve,args=(key,info),daemon=True).start()
for i in range(100):
    if info.get('discoveryReady'):break
    time.sleep(.01)
assert info.get('discoveryReady')
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client:
    client.settimeout(1)
    client.sendto(packet,('127.0.0.1',discovery.PORT))
    answer,peer=client.recvfrom(128)
    assert answer[:24]==b'RBA1'+body[4:]+socket.inet_aton('127.0.0.1')
    assert hmac.compare_digest(answer[24:],hmac.digest(key,answer[:24],'sha256'))
print('Discovery OK')
