"""Private JPEGs from confirmed visits. No background queue of camera frames."""
from datetime import datetime
import os,re,tempfile,threading
from pathlib import Path

class Album:
    def __init__(self,root):
        self.root=Path(root)
        self.disabled=self.root.parent/'petcat-photos-disabled'
        self.enabled=not self.disabled.exists()
        self.lock=threading.Lock()
        self.version=0
        self.visit=None
        self.error=False

    def state(self):
        return dict(photoEnabled=self.enabled,photoVersion=self.version,photoError=self.error)

    def toggle(self,on):
        with self.lock:
            if on:self.disabled.unlink(missing_ok=True)
            else:self.disabled.touch(mode=0o600)
            self.enabled=on
            self.error=False

    @staticmethod
    def valid(name):
        return bool(re.fullmatch(r'[0-9]{8}-[0-9]{6}-[0-9]{6}\.jpg',name))

    def files(self):
        with self.lock:
            return sorted((p.name for p in self.root.glob('*.jpg') if self.valid(p.name)
                           and not p.is_symlink() and p.is_file()),reverse=True)

    def file(self,name,remove=False):
        with self.lock:
            path=self.root/name
            if not self.valid(name) or path.is_symlink():raise FileNotFoundError()
            if not remove:return path.read_bytes()
            path.unlink()
            if name==getattr(self,'name',None):self.best=float('inf')
            self.version+=1

    def consider(self,visit,data,jpeg,now):
        if data['faces'] or data['hands'] or data.get('animalError'):return
        x,y,confidence=data['cat']
        if confidence<60 or not jpeg.startswith(b'\xff\xd8'):return
        score=confidence-(abs(x)+abs(y))*.12
        with self.lock:
            if not self.enabled:return
            if self.visit!=visit:
                self.visit=visit
                self.name=datetime.now().strftime('%Y%m%d-%H%M%S-%f.jpg')
                self.start=now
                self.best=-1
            if now-self.start>10 or score<=self.best:return
            try:
                self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=self.root,delete=False) as tmp:
                    try:
                        tmp.write(jpeg)
                        tmp.flush()
                        os.replace(tmp.name,self.root/self.name)
                    finally:
                        Path(tmp.name).unlink(missing_ok=True)
                self.best=score
                self.version+=1
                self.error=False
            except OSError:
                self.error=True

album=Album('work/petcat-photos')
