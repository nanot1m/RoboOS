"""Small local expression rules. No speech or user profile is retained here."""
import re
import time

DAY=('Бодрое утро','Дневное спокойствие','Тёплый вечер','Тихая ночь')
FEELING=('','Радость','Любопытство','Нежность','Удивление','Сочувствие')
STYLE=('', 'Порадуйся вместе с собеседником.', 'Прояви интерес к теме.',
       'Ответь тепло и просто.', 'Отреагируй с лёгким удивлением.',
       'Ответь бережно, без шуток и непрошеных советов.')

def period(hour):
    return 0 if 6<=hour<11 else 1 if 11<=hour<18 else 2 if 18<=hour<23 else 3

def reaction(text):
    s=' '.join(re.findall(r'[а-яa-z0-9]+',text.lower().replace('ё','е')))
    if re.search(r'\b(мне (грустно|плохо|одиноко|страшно|тяжело|тревожно)|я (устал[аи]?|расстроен[аы]?|грущу|переживаю)|не получилось|тяжелый день|плохие новости)\b',s):return 5
    if re.search(r'\b(не рад|не люблю|не нравится|не молодец|не надо радоваться|не получилось бы)\b',s):return 0
    if re.search(r'\b(спасибо|благодарю|молодец|люблю тебя|ты лучший|обнимаю|скучал по тебе)\b',s):return 3
    if re.search(r'\b(ура|получилось|мы победили|я рад[а]?|отличные новости|я справил(ся|ась))\b',s):return 1
    if re.search(r'\b(ого|ничего себе|представляешь|вот это да|невероятно)\b',s):return 4
    if re.search(r'\b(почему|зачем|интересно|как устроен[аы]?|как работает|расскажи)\b',s):return 2
    return 0

def tone(text):
    hint=STYLE[reaction(text)]
    if period(time.localtime().tm_hour)==3:hint+=' Ночью говори спокойно и кратко.'
    return hint

class Character:
    def __init__(self):
        self.reset()
        self.previous=None
        self.refresh=0
    def reset(self):
        self.feeling=0
        self.until=0
    def respond(self,text,now):
        self.feeling=reaction(text)
        self.until=now+45
    def sync(self,dev,ui,hands,paused,now):
        if paused or now>=self.until:self.reset()
        day=period(time.localtime().tm_hour)
        attention=1 if ui['busy'] else 2 if hands['conversation'] and hands['speakingNow'] and not ui['voice'] else 0
        ui.update(dayPhase=day,dayMood=DAY[day],feeling=self.feeling,expression=FEELING[self.feeling])
        if paused:
            self.previous=None
            return
        code=f"M{day}{self.feeling}{attention}{ui['motionLevel']}\n".encode()
        if code!=self.previous or now>=self.refresh:
            dev.sendall(code)
            self.previous=code
            self.refresh=now+(1 if attention else 10)
