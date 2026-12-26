from pathlib import Path
import os,secrets
os.umask(0o077)
Path('work').mkdir(exist_ok=True)
key=Path('work/pair.key')
if not key.exists(): key.write_text(secrets.token_hex(32))
Path('firmware/RoboOS/secrets.h').write_text(f'#define ROBO_KEY "{key.read_text()}"\n')
