"""Read-only, on-demand Apple Mail and EventKit queries."""
import re
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/'work'
APP=ROOT/'RoboPersonal.app'
LABELS={'gmail':'Gmail','calendar':'Календарь'}

def intent(text):
    s=text.casefold().replace('ё','е')
    if re.search(r'\bпочт[ауыое]\b|\bписьм[оауе]|писем|непрочитан|gmail|джимейл|джи мейл|гмейл',s):return 'gmail'
    if 'до встречи' in s or 'позавтра' in s:return
    if re.search(r'календар|расписани|\bвстреч[аиуе]?\b|событи|планы на (сегодня|завтра)|что у меня (на )?(сегодня|завтра)',s):
        if 'завтра' in s:return 'tomorrow'
        return 'next' if re.search('ближайш|следующ|когда',s) else 'today'

def fetch(mode):
    with tempfile.NamedTemporaryFile(dir=ROOT) as output:
        subprocess.run(['/usr/bin/open','-n','-W','-g','--stdout',output.name,str(APP),'--args',mode],
                       timeout=24,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        return output.read(4096).decode().strip()

def query(mode):
    try:raw=fetch(mode)
    except (OSError,ValueError,subprocess.SubprocessError):raw=''
    if raw=='denied':
        return False,'Разреши RoboPersonal доступ в настройках конфиденциальности macOS. Раздел «Автоматизация» для Почты или «Календари» для событий.'
    if raw=='missing':return False,'Добавь аккаунт Google в Почту на Mac и включи синхронизацию почты.'
    lines=raw.splitlines()
    if not lines or not lines[0].isdigit():
        return False,'Не удалось получить данные. Проверь разрешения macOS и повтори запрос.'
    n=int(lines[0])
    if mode=='gmail':
        return True,(f'В Gmail непрочитанных входящих — {n}.' if n else 'В Gmail нет непрочитанных входящих.')
    if mode=='next':
        return True,('Ближайшее событие — '+lines[1]+'.' if n and len(lines)>1 else 'В ближайшие 30 дней встреч с указанием времени нет.')
    day='Завтра' if mode=='tomorrow' else 'До конца дня'
    return True,(f'{day} событий нет.' if not n else f'{day} событий — {n}. '+'. '.join(lines[1:])+'.')

def flag(source):return ROOT/('use-'+source)

def state():
    return {source:flag(source).exists() for source in LABELS}

def connect(source,enable):
    if not enable:
        flag(source).unlink(missing_ok=True)
        return 'Отключено.'
    ok,msg=query('gmail' if source=='gmail' else 'today')
    if ok:
        flag(source).touch()
        return 'Подключено.'
    return msg

def answer(text):
    mode=intent(text)
    if not mode:return
    source='gmail' if mode=='gmail' else 'calendar'
    if not flag(source).exists():return 'Подключи '+LABELS[source]+' в разделе «Личные сервисы» панели Робо.'
    if re.search('удал|добав|перенес|отправ|отмен|созда|запиши',text.casefold()):
        return 'Я могу только проверить число непрочитанных писем или расписание.'
    return query(mode)[1]
