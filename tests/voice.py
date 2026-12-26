"""Run under work/env/bin/python from repo root after compiling tests/codec.cpp."""
from core import dialogue as d
import os,audioop,wave,subprocess
class Socket:
    def __init__(self):self.sent=[]
    def sendall(self,data):self.sent.append(data)
def test():
    raw=os.urandom(32000)
    packed=audioop.lin2adpcm(raw,2,None)[0]
    decoded=audioop.adpcm2lin(packed,2,None)[0]
    result=subprocess.check_output(['work/codec'],input=raw)
    assert result[::5]==packed
    assert b''.join(result[i:i+4] for i in range(1,len(result),5))==decoded
    with wave.open('work/testvoice.wav') as f:sample=f.readframes(50000)+bytes(48000)
    compressed=audioop.lin2adpcm(sample,2,None)[0]
    sock=Socket()
    capture=d.Capture()
    try:
        for i in range(0,len(compressed),1600):
            capture.accept([0,0,110,1],compressed[i:i+1600],sock)
        assert sock.sent==[b'E']
        capture.accept([0,1,0,1],b'',sock)
        assert d.ui['busy'] and not capture.data
        d.cancel(True)
        assert not d.ui['busy'] and not d.history
    finally:
        if capture.vad:capture.vad.terminate()
if __name__=='__main__':test()
