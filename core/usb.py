"""RoboOS USB console. Requires pyserial."""
import sys, time, serial, re
from serial.tools.list_ports import comports

def status(port):
    for _ in range(4):
        port.write(b'?')
        line=port.readline().decode(errors='replace').strip()
        if 'RoboOS 1.4.0' in line:
            print(line,flush=True)
            return {k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)}
    raise RuntimeError('No RoboOS response')

if __name__=='__main__':
    ports=[p.device for p in comports() if (p.vid,p.pid)==(0x303a,0x1001)]
    if len(ports)!=1: raise SystemExit(f'Expected one ESP32-S3 USB port, found {ports}')
    cmd=sys.argv[1] if len(sys.argv)>1 else '?'
    with serial.Serial(ports[0],115200,timeout=.7,exclusive=True) as port:
        time.sleep(.6)
        port.reset_input_buffer()
        first=status(port)
        if cmd=='test':
            try:
                for action,delay,mood in [('q3',.45,3),('d',.5,12),('',3,13),('',3,14),('s',2.4,9),('',3,10),('',5,11),('h',1.7,1)]:
                    port.write(action.encode())
                    time.sleep(delay)
                    data=status(port)
                    assert data['frames']>first['frames'] and data['mood']==mood,data
                    first=data
            finally:
                port.write(b'vh')
        elif cmd!='?':
            if len(cmd)!=1 or cmd not in '012345678hsdqvxgb': raise SystemExit('Unknown command')
            port.write(cmd.encode())
            time.sleep(.35)
            status(port)
