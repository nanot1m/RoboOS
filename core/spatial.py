"""Short-lived focus state. No images, audio or locations persisted."""
from pathlib import Path
import time

class Focus:
    def __init__(self,path):
        self.path=path
        try:self.mode=int(path.read_text())
        except (OSError,ValueError):self.mode=1
        if self.mode not in (0,1,2):self.mode=1
        self.reset()

    def reset(self):
        self.point=None
        self.last=self.measured=self.called=-100
        self.side=self.hint=0
        self.seeking=self.available=False

    def packet(self,value,now):
        self.available=True
        self.seeking=value>=10
        self.side=value%10-1
        self.measured=now

    def bearing(self,t):
        if not self.mode or t-self.measured>1:return 0
        return -self.side if self.mode==2 else self.side

    def call(self,t):
        if not self.mode or not self.available:return b''
        self.called=t
        self.hint=self.bearing(t)
        return {0:b'u',1:b'O',-1:b'o'}[self.hint]

    def choose(self,faces,t):
        if not faces:return None
        # Resolve ambiguity once, then follow position, not bounding box size.
        if len(faces)>1 and self.hint and t-self.called<2:
            candidates=[f for f in faces if f[0]*self.hint>10]
            if candidates:
                self.point=candidates[0][:2]
                self.last=t
                self.hint=0
        if self.point and t-self.last<2.5:
            x,y=self.point
            face=min(faces,key=lambda f:(x-f[0])**2+(y-f[1])**2)
        else:face=faces[0]
        self.point=face[:2]
        self.last=t
        return self.point

    def state(self):
        return dict(spatialMode=self.mode,spatialReady=self.available,
                    searching=self.seeking,soundSide=self.bearing(time.monotonic()))

focus=Focus(Path(__file__).resolve().parents[1]/'work'/'spatial-mode')
