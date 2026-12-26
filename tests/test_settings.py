from local_controls import Settings,parse
s=Settings()
echo=lambda target:target
s.apply(None,lambda _: (60,49),initial=True)
def check(text,expected):
    command=parse(text)
    assert command,text
    assert s.execute(command,echo)
    assert s.current==expected,(text,s.current)
check('Робо, говори потише!',(50,49))
check('Сделай экран поярче',(50,59))
check('Яркость экрана на тридцать пять процентов.',(50,35))
check('Уменьши громкость на 5%',(45,35))
check('Поставь громкость на 0',(0,35))
check('Включи звук',(45,35))
check('Вечерний режим',(20,18))
check('Верни как было',(45,35))
assert s.previous is None
check('Громкость 120 процентов',(45,35))
check('Включи рабочий режим',(30,45))
check('Обычный режим',(60,49))
for t in ('не выключай звук','как сделать экран ярче','яркость -12','громкость 0.5','звук на телевизоре','повтори говори тише','почему стало тише','расскажи про вечерний режим'):
    assert parse(t) is None,t
try:s.execute(('work',0),lambda _: (0,0))
except ValueError:pass
else:raise AssertionError()
assert s.current==(60,49)
