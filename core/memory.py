"""Private, opt-in notes. Only the controller writes the local store."""
import json,os,re,tempfile,threading,uuid
from datetime import datetime
from pathlib import Path

def clean(text):
    return ' '.join(text.split()).strip(' .,!?…:;—')

def normal(text):
    return ' '.join(re.findall(r'[а-яa-z0-9]+',text.lower().replace('ё','е')))

def intent(text):
    s=re.sub(r'^(?:робо|роба|robo)[,!: ]+','',text.strip(),flags=re.I)
    s=re.sub(r'^пожалуйста[, ]+','',clean(s),flags=re.I)
    if normal(s) in ('что ты обо мне помнишь','что ты обо мне запомнил','что ты знаешь обо мне','что ты помнишь обо мне'):
        return 'recall',''
    if normal(s) in ('запомни это','запомни наш разговор','запомни этот разговор','запомни последнюю реплику','сохрани наш разговор'):
        return 'exchange',''
    m=re.fullmatch(r'(?:запомни|запиши в память|сохрани в памяти)(?:[, :—]+(?:что[, ]+)?(.*))?',s,re.I)
    if m:return 'save',clean(m[1] or '')
    m=re.fullmatch(r'забудь(?:[, :—]+(?:что |про |о )?(.*))?',s,re.I)
    if m:return 'forget',clean(m[1] or '')
    m=re.fullmatch(r'(?:что ты (?:помнишь|запомнил)|что у тебя в памяти|вспомни|напомни мне про)(?: (?:про |о |об )?(.+))?',s,re.I)
    if m and (m[1] or not s.lower().startswith('напомни мне')):
        topic=clean(m[1] or '')
        if normal(topic) in ('мне','обо мне','нас','наших разговорах'):topic=''
        return 'recall',topic
    return None

def terms(text):
    ignored=set('что как когда почему какой какая какие сколько где кто мне мой моя мои меня тебе тебя наш это или для про помнишь любишь люблю было это самый такой что'.split())
    return {w[:5] for w in normal(text).split() if len(w)>=3 and w not in ignored}

def matches(rows,text):
    keys=terms(text)
    scores=[(len(keys & terms(row['text'])),i,row) for i,row in enumerate(rows)]
    return [r for score,_,r in sorted(scores,reverse=True) if score]

def context(rows,text):
    found=matches(rows,text)
    if not found and re.search(r'\b(мой|моя|мне|меня|моё|мои|предпочитаю|люблю|посоветуй|порекомендуй)\b',text,re.I):
        found=[r for r in reversed(rows) if r['kind']=='Предпочтение']
    return [r['date']+' — '+r['text'] for r in found[:3]]

def category(text):
    if re.search(r'\b(люблю|предпочитаю|любимый|любимая|нравится|нравятся|любимое|обожаю)\b',text,re.I):return 'Предпочтение'
    if re.search(r'\b(сегодня|вчера|вместе|мы|завтра|встретились)\b',text,re.I):return 'Событие'
    return 'Заметка'

class Memory:
    def __init__(self,path):
        self.path=Path(path)
        self.lock=threading.RLock()
        self.version=0
        self.error=False
        try:
            self.rows=json.loads(self.path.read_text())
            if not isinstance(self.rows,list) or any(not all(isinstance(r[k],str) for k in ('id','date','kind','text')) for r in self.rows):
                raise ValueError()
        except FileNotFoundError:self.rows=[]
        except (OSError,ValueError,TypeError,KeyError):
            self.rows=[]
            self.error=True

    def snapshot(self):
        with self.lock:return self.rows[:]

    def write(self,rows):
        if self.error:raise OSError('unreadable memory')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile('w',dir=self.path.parent,delete=False,encoding='utf-8') as f:
            try:
                json.dump(rows,f,ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
                os.replace(f.name,self.path)
            finally:Path(f.name).unlink(missing_ok=True)
        self.rows=rows
        self.version+=1

    def update(self,text,uid=None,kind=None):
        with self.lock:
            text=clean(text)
            if not normal(text) or len(text)>600:raise ValueError('Нужен текст до 600 символов.')
            if re.search(r'\b(парол\w*|пин код|секретный ключ|номер карты|код подтверждения)\b',normal(text)):
                raise ValueError('Пароли и платёжные данные лучше не сохранять.')
            if any(normal(r['text'])==normal(text) and r['id']!=uid for r in self.rows):
                raise ValueError('Такая запись уже есть.')
            if uid and not any(r['id']==uid for r in self.rows):raise ValueError('Запись не найдена.')
            row=dict(id=uid or uuid.uuid4().hex,date=datetime.now().strftime('%d.%m.%Y %H:%M'),text=text,kind=kind or category(text))
            self.write([r for r in self.rows if r['id']!=uid]+[row])

    def delete(self,uid):
        with self.lock:
            rows=[r for r in self.rows if r['id']!=uid]
            if len(rows)==len(self.rows):raise ValueError('Запись не найдена.')
            self.write(rows)

    def answer(self,cmd,history):
        action,text=cmd
        with self.lock:
            if self.error:return 'Не могу прочитать память. Проверь файл на Mac.'
            try:
                if action=='exchange':
                    if len(history)<2:return 'Пока нет разговора для сохранения.'
                    self.update('Пользователь — '+history[-2]['content']+'. Робо — '+history[-1]['content'],kind='Разговор')
                    return 'Сохранил последний вопрос и ответ.'
                if action=='save':
                    if not text:return 'Что запомнить? Скажи «Запомни» и саму фразу.'
                    self.update(text)
                    return 'Запомнил. '+text+'.' if len(text)<=100 else 'Запомнил. Проверь запись в панели.'
                if action=='forget':
                    if not text or normal(text) in ('все','все записи','меня','это'):return 'Уточни запись или удали её в панели.'
                    found=[r for r in self.rows if normal(text)==normal(r['text'])]
                    if not found:found=[r for r in self.rows if ' '+normal(text)+' ' in ' '+normal(r['text'])+' ']
                    if not found:return 'Не нашёл такой записи.'
                    if len(found)>1:return 'Нашёл несколько записей. Уточни, какую забыть.'
                    self.delete(found[0]['id'])
                    history.clear()
                    return 'Забыл.'
                found=matches(self.rows,text) if text else self.rows[::-1]
                if not found:return 'Об этом у меня пока нет записей.'
                return 'В памяти — '+'. '.join(r['text'] for r in found[:3])[:190]+'.'
            except ValueError as e:return str(e)
            except OSError:return 'Не удалось изменить память на Mac.'
