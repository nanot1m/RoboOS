from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import personal as p
with TemporaryDirectory() as root, patch.object(p,'ROOT',Path(root)), patch.object(p,'fetch') as fetch:
    assert p.intent('До встречи!') is None
    assert p.intent('Робо, что у меня завтра?')=='tomorrow'
    assert p.intent('Когда следующая встреча?')=='next'
    assert p.intent('Проверь почту')=='gmail'
    assert 'Подключи' in p.answer('Сколько непрочитанных писем?')
    fetch.assert_not_called()
    fetch.return_value='missing'
    assert 'Google' in p.connect('gmail',True) and not p.state()['gmail']
    fetch.return_value='7'
    p.connect('gmail',True)
    assert '7' in p.answer('Что в Gmail?')
    fetch.return_value='denied'
    assert 'Разреши' in p.connect('calendar',True)
    fetch.return_value='1\n10:00 — Совещание'
    assert 'Совещание' not in p.connect('calendar',True)
    assert 'Совещание' in p.answer('Какие встречи завтра?')
    assert fetch.call_args.args==('tomorrow',)
    assert 'только' in p.answer('Удали встречу')
    p.connect('calendar',False)
    assert not p.state()['calendar']
print('personal OK')
