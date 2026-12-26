"""Measure trailing silence after speech. Input is partial 16 kHz PCM, in RAM."""
import sys,base64,numpy as np
from faster_whisper.vad import get_speech_timestamps,VadOptions
options=VadOptions(threshold=.43,neg_threshold=.25,min_speech_duration_ms=210,min_silence_duration_ms=500,speech_pad_ms=0)
def finished(pcm):
    a=np.frombuffer(pcm,dtype='<i2').astype(np.float32)
    if len(a)<19200:return False
    a-=a.mean()
    level=np.percentile(np.abs(a),99.8)
    if level<70:return False
    a=np.clip(a*(.78/level),-1,1)
    speech=get_speech_timestamps(a,options)
    return bool(speech and len(a)-speech[-1]['end']>=14400)
if __name__=='__main__':
    for line in sys.stdin.buffer:
        try:print(int(finished(base64.b64decode(line))),flush=True)
        except Exception:print(0,flush=True)
