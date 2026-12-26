"""USB provisioning for the paired robot. Credentials stay out of HTTP and logs."""
import ipaddress
import re
import subprocess
import threading
import time
from pathlib import Path

import serial
from serial.tools.list_ports import comports

ROOT=Path(__file__).resolve().parents[1]
def robot_serial():
    try:return (ROOT/'work/robot-serial').read_text().strip().upper()
    except OSError:return ''

class SetupError(Exception):
    pass

def device():
    expected=robot_serial()
    if not expected:return None
    for port in comports():
        if (port.vid,port.pid)==(0x303a,0x1001) and (port.serial_number or '').upper()==expected:
            return port.device

def address():
    ports=subprocess.run(['/usr/sbin/networksetup','-listallhardwareports'],capture_output=True,text=True)
    match=re.search(r'(?:Wi-Fi|AirPort)\s*\n[^\n]*?\b(en\d+)\b',ports.stdout)
    iface=match[1] if match else 'en0'
    result=subprocess.run(['/usr/sbin/ipconfig','getifaddr',iface],capture_output=True,text=True)
    try:
        ip=ipaddress.IPv4Address(result.stdout.strip())
        if not ip.is_link_local and not ip.is_loopback and not ip.is_unspecified:return str(ip)
    except ValueError:pass
    raise SetupError('Сначала подключи Mac к новой сети Wi-Fi.')

def ask(label,hidden=False):
    script='tell current application to activate\ntext returned of (display dialog "'+label+'" default answer "" with title "Робо · Настройка по USB" buttons {"Отмена","Далее"} default button 2 cancel button 1'+(' with hidden answer' if hidden else '')+')'
    result=subprocess.run(['/usr/bin/osascript','-e',script],capture_output=True)
    if result.returncode:raise SetupError('Настройка отменена.')
    return result.stdout.removesuffix(b'\n')

def read_until(dev,marker):
    deadline=time.monotonic()+3
    while time.monotonic()<deadline:
        line=dev.readline(512)
        if marker in line:return True
        if line.strip()==b'FULL':raise SetupError('Все 8 мест заняты. Удали ненужную сеть по USB.')
        if line.strip()==b'NOT_FOUND':raise SetupError('Такого имени сети нет в памяти Робо.')
        if line.strip()==b'SAVE_ERROR':raise SetupError('Ошибка записи в память Робо.')
    return False

def transfer(port,ssid,password,ip):
    if (ROOT/'work/updating').exists():raise SetupError('Дождись завершения обновления.')
    with serial.Serial(port,115200,timeout=.4,write_timeout=2,exclusive=True) as dev:
        time.sleep(.25)
        dev.reset_input_buffer()
        dev.write(b'!')
        if not read_until(dev,b'Sight setup=1 multi=1 '):
            raise SetupError('Робо не ответил по USB. Проверь кабель и закрой монитор порта Arduino.')
        packet=f'^{ssid.hex()}\n'.encode() if password is None else f'W{ssid.hex()} {password.hex()} {ip}\n'.encode()
        dev.write(packet)
        if not read_until(dev,b'SAVED'):
            raise SetupError('Нет подтверждения записи. Проверь подключение Робо и попробуй снова.')

def configure(forget=False):
    if not device():raise SetupError('Подключи Робо к Mac кабелем USB с передачей данных.')
    if forget:
        ssid=ask('Введи точное имя сети для удаления. «Далее» удалит её из памяти Робо и перезапустит его.')
        if not 1<=len(ssid)<=32 or b'\0' in ssid:raise SetupError('Проверь имя сети.')
        port=device()
        if not port:raise SetupError('Кабель отключён.')
        return transfer(port,ssid,None,None)
    ip=address()
    ssid=ask('Подключи Mac к нужной сети. Введи её точное имя (SSID, 2,4 ГГц). Робо запомнит до 8 сетей.')
    if not 1<=len(ssid)<=32 or b'\0' in ssid:raise SetupError('Имя сети должно занимать от 1 до 32 байт.')
    password=ask('Пароль Wi-Fi сохранится на Робо. Нажми «Далее», чтобы добавить или обновить сеть и перезапустить Робо.',True)
    if not 8<=len(password)<=63 or b'\0' in password:raise SetupError('Пароль должен занимать от 8 до 63 байт.')
    port=device()
    if not port:raise SetupError('Кабель отключён. Повтори настройку.')
    if address()!=ip:raise SetupError('Адрес Mac изменился. Повтори настройку.')
    transfer(port,ssid,password,ip)

class Wizard:
    def __init__(self):
        self.lock=threading.Lock()
        self.busy=False
        self.checked=-10
        self.available=False
        self.message=''
        self.saved=None

    def state(self,last):
        now=time.monotonic()
        with self.lock:
            if now-self.checked>=2:
                try:self.available=bool(device())
                except OSError:self.available=False
                self.checked=now
            msg=self.message
            if self.saved is not None:
                if last>self.saved+2 and now-last<4:
                    self.message=msg='Робо подключён к Mac по Wi-Fi.'
                    self.saved=None
                elif now-self.saved>60:
                    msg='Нет связи. Проверь имя сети, пароль и подключение Mac к той же сети.'
            return dict(usbReady=self.available,wifiBusy=self.busy,wifiMessage=msg)

    def start(self,forget=False):
        with self.lock:
            if self.busy:return
            self.busy=True
            self.saved=None
            self.message='Введи данные в системном окне macOS.'
            threading.Thread(target=self.run,args=(forget,),daemon=True).start()

    def run(self,forget=False):
        msg='Не удалось настроить сеть.'
        saved=None
        try:
            configure(forget)
            msg='Настройки сохранены. Жду подключения по Wi-Fi…'
            if forget:msg='Сеть удалена. Робо перезапускается.'
            else:saved=time.monotonic()
        except SetupError as exc:msg=str(exc)
        except (OSError,subprocess.SubprocessError):msg='USB недоступен. Закрой монитор порта Arduino и проверь кабель.'
        finally:
            with self.lock:
                self.saved=saved
                self.message=msg
                self.busy=False

wizard=Wizard()

if __name__=='__main__':
    wizard.run()
    print(wizard.message)
    subprocess.run(['/usr/bin/osascript','-e','display notification "'+wizard.message+'" with title "RoboOS"'])
    raise SystemExit(int(wizard.saved is None))
