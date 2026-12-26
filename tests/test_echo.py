"""PYTHONPATH=core work/speech/bin/python tests/test_echo.py"""
import numpy as np
from echo import Echo
rng=np.random.default_rng(42)
reference=rng.normal(0,2000,32000).astype('<i2')
mic=np.pad(reference.astype(float)*.03,(1585,0))
processor=Echo(reference.tobytes())
for pos in range(0,32000,3200):
    chunk=mic[pos:pos+3200].copy()
    if pos>=16000:chunk+=rng.normal(0,800,3200)
    out=np.frombuffer(processor.filter(chunk.astype('<i2').tobytes()),'<i2')
    assert len(out)==3200
    assert out.std()<5 if pos<16000 else out.std()>1000
