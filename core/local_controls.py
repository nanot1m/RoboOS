"""Local controls for Robo's own speaker and screen. Only match complete requests."""
import re

PRESETS={'work':(30,45),'evening':(20,18),'default':(60,49)}
NAMES={'work':'Рабочий режим','evening':'Вечерний режим','default':'Обычный режим'}
KEYS=('volume','brightness')
UNITS='ноль один два три четыре пять шесть семь восемь девять'.split()
NUMBERS={word:i for i,word in enumerate(UNITS+'десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать'.split())}
for i,word in enumerate('двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто'.split(),2):
    NUMBERS[word]=10*i
    for j,u in enumerate(UNITS[1:],1):NUMBERS[word+' '+u]=10*i+j
NUMBERS.update({'сто':100,'нуль':0,'половину':50,'максимум':100,'минимум':0})

def parse(text):
    s=re.sub(r'[,!?:.]+(?!\d)',' ',text.lower().replace('ё','е'))
    s=' '.join(s.split())
    s=re.sub(r'^(?:робо |роба |robo )','',s)
    s=s.removeprefix('пожалуйста ').removesuffix(' пожалуйста')
    if s in ('верни как было','верни как раньше','отмени изменение','верни прежние настройки'):return 'undo',0
    if s in ('включи звук','верни звук','верни громкость'):return 'restore',0
    if s in ('выключи звук','убери звук','громкость на ноль'):return 'volume',0
    if s in ('включи экран','верни яркость'):return 'restore',1
    if s in ('погаси экран','выключи экран'):return 'brightness',0
    if s in ('какая громкость','какая сейчас громкость','какая яркость','какая яркость экрана','какие сейчас настройки'):return 'status',0
    for key,label in NAMES.items():
        if s.removeprefix('включи ')==label.lower():return key,0
    m=re.fullmatch(r'(?:(?:говори|скажи|сделай|будь) )?(?:немного |чуть )?(потише|тише|погромче|громче)',s)
    if m:return 'volumeStep',-10 if 'тише' in s else 10
    m=re.fullmatch(r'(?:сделай )?(?:экран )?(поярче|ярче|потемнее|темнее|тусклее)(?: экран)?',s)
    if m:return 'brightnessStep',10 if 'ярче' in s else -10
    m=re.fullmatch(r'(?:(установи|поставь|сделай|выставь|увеличь|уменьши|прибавь|убавь) )?(громкость|звук|яркость(?: экрана)?) (?:(на|до) )?(.+?)(?:\s*%| процент(?:а|ов)?)?',s)
    if not m:return
    verb,key,prep,number=m.groups()
    n=int(number) if re.fullmatch('[0-9]{1,3}',number) else NUMBERS.get(number)
    if n is None:return
    if n>100:return 'invalid',0
    key='brightness' if key.startswith('яркость') else 'volume'
    if prep!='до' and verb in ('увеличь','уменьши','прибавь','убавь'):
        return key+'Step',n if verb in ('увеличь','прибавь') else -n
    return key,n

class Settings:
    def __init__(self):
        self.current=None
        self.previous=None
        self.last_on=list(PRESETS['default'])

    def apply(self,target,exchange,initial=False,undo=False):
        actual=exchange(target)
        if target is not None and actual!=target:raise ValueError('settings mismatch')
        if initial or undo:self.previous=None
        elif actual!=self.current:self.previous=self.current
        for i,n in enumerate(actual):
            if n:self.last_on[i]=n
        self.current=actual

    def execute(self,command,exchange):
        key,n=command
        values=list(self.current)
        if key=='invalid':return 'Назови значение от нуля до ста.'
        if key=='status':return f'Громкость {values[0]}%, яркость {values[1]}%.'
        if key=='undo':
            if self.previous is None:return 'Пока нечего отменять.'
            values=self.previous
        elif key in PRESETS:values=PRESETS[key]
        elif key=='restore':values[n]=self.last_on[n]
        else:
            i=KEYS.index(key.removesuffix('Step'))
            values[i]=max(0,min(100,values[i]+n)) if key.endswith('Step') else n
        self.apply(tuple(values),exchange,undo=key=='undo')
        if key in NAMES:return NAMES[key]+'.'
        if key=='undo':return 'Вернул прежние настройки.'
        if key.startswith('volume') or (key=='restore' and n==0):return f'Громкость {values[0]}%.'
        return f'Яркость {values[1]}%.'
