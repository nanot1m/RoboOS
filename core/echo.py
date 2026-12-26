"""Suppress residual loudspeaker harmonics after the CoreS3 AEC."""
import numpy as np
class Echo:
    def __init__(self,data):
        self.ref=np.pad(np.frombuffer(data,'<i2').astype('float32'),(6400,9600))
        self.size=0
        self.delay=1585
        self.win=np.hanning(512)
    def filter(self,data):
        x=np.frombuffer(data,'<i2').astype('float32')
        n=len(x)
        pos=self.size+6400
        if pos+n+3200>len(self.ref):return bytes(len(data))
        x-=x.mean()
        if self.size<16000:
            ref=self.ref[pos-3200:pos+n+3200]
            c=np.correlate(ref,x,'valid')
            lag=np.argmax(abs(c))
            if abs(c[lag])>.15*np.linalg.norm(ref[lag:lag+n])*np.linalg.norm(x):
                self.delay=1585+1600*round((3200-lag-1585)/1600)
        # Overlap-add at 10 ms intervals. Include late reflections from the last 40 ms.
        def spectrum(v):
            frames=np.lib.stride_tricks.sliding_window_view(v,512)[::160]
            return np.fft.rfft(frames*self.win)
        offset=pos-self.delay-320
        far=abs(spectrum(self.ref[offset-640:offset+n+640]))
        near=spectrum(np.pad(x,320))
        level=np.maximum.reduce([far[i:i+len(near)]*weight for i,weight in enumerate((.15,.22,.33,.7,1))])
        level=np.maximum(level,.55*np.maximum(np.roll(level,1,1),np.roll(level,-1,1)))
        mask=np.clip((abs(near)-.14*level-160)/(abs(near)+1),0,1)**2
        mask[:,:5]=0
        clean=np.zeros(n+640)
        for i,frame in enumerate(np.fft.irfft(near*mask)):
            clean[i*160:i*160+512]+=frame*self.win
        y=clean[320:-320]
        # Gate weak residuals before Silero normalizes them as full-volume speech.
        for start in range(0,n,1600):
            block=y[start:start+1600]
            if self.size+start<6400 or block.std()<12:block.fill(0)
        self.size+=n
        return np.clip(y*10,-32768,32767).astype('<i2').tobytes()
