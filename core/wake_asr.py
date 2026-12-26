"""Streaming local VAD. Only accepted utterances leave this process."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import base64,sys,json,numpy as np
from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions,get_speech_timestamps
from wakewords import parse
def load_model(device):
    return WhisperModel('work/asr',device=device,compute_type='float16' if device=='mps' else 'int8',cpu_threads=4,local_files_only=True)
accelerated=False
opts=VadOptions(threshold=.39,neg_threshold=.24,min_speech_duration_ms=155,min_silence_duration_ms=365,speech_pad_ms=0)
duplex_opts=VadOptions(threshold=.72,neg_threshold=.38,min_speech_duration_ms=215,min_silence_duration_ms=240,speech_pad_ms=0)
def decode(audio,active):
    segs,_=model.transcribe(audio,language='ru',beam_size=1,temperature=0,condition_on_previous_text=False,without_timestamps=True,initial_prompt='Робо.' if not active else None)
    text=' '.join(s.text.strip() for s in segs if s.no_speech_prob<.72 and s.avg_logprob>-.97)
    if any(w in text.lower() for w in ('продолжение следует','субтитр','спасибо за просмотр','редактор субтитров')):return None
    return parse(text,active)
def recog(audio,active):
    global model,accelerated
    try:return decode(audio,active)
    except (RuntimeError,ValueError):
        if not accelerated:raise
        accelerated=False
        model=load_model('cpu')
        return decode(audio,active)
try:
    model=load_model('mps')
    accelerated=True
    recog(np.zeros(16000,dtype='float32'),True)
except (RuntimeError,ValueError):
    accelerated=False
    model=load_model('cpu')

from echo import Echo

class Segment:
    def __init__(self):
        self.pcm=bytearray()
        self.speaking=False
        self.fresh=0
    def add(self,pcm,active,playing=False):
        self.pcm.extend(pcm)
        self.fresh+=len(pcm)
        if self.fresh<3200 or len(self.pcm)<9600:return None
        self.fresh=0
        a=np.frombuffer(self.pcm,dtype='<i2').astype('float32')
        a-=a.mean()
        scale=np.percentile(np.abs(a),99.8)
        a=np.clip(a*(.78/max(80,scale)),-1,1)
        regions=get_speech_timestamps(a,duplex_opts if playing else opts) if scale>55 else []
        if not regions:
            self.speaking=False
            self.pcm=self.pcm[-20800:]
            return None
        start=max(0,regions[0]['start']-4000)
        end=regions[-1]['end']
        self.speaking=True
        if len(a)-end<(8000 if active else 7680) and len(a)<(320000 if active else 192000):return None
        result=recog(a[start:end+4000],active)
        self.__init__()
        return result
if __name__=='__main__':
    seg=Segment();generation=None
    print('READY',flush=True)
    for line in sys.stdin.buffer:
        try:
            num,active,raw=line.split()
            if num!=generation:seg=Segment();generation=num
            data=base64.b64decode(raw)
            if active==b'2':
                seg.echo=Echo(data)
                result=None
            else:
                if active==b'3':
                    if not getattr(seg,'echo',None):raise ValueError('missing reference')
                    data=seg.echo.filter(data)
                result=seg.add(data,active!=b'0',active==b'3')
            print(json.dumps([seg.speaking,result],ensure_ascii=False),flush=True)
        except Exception:
            seg=Segment()
            print('[false,null]',flush=True)
