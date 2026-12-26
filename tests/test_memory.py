from memory import Memory,intent,context
import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'memory.json'
    m=Memory(p)
    history=[dict(content='Вопрос'),dict(content='Ответ')]
    def ask(s):return m.answer(intent(s),history)
    assert ask('Робо, запомни, что я люблю джаз!').startswith('Запомнил.')
    assert p.stat().st_mode&0o777==0o600
    m=Memory(p)
    assert 'джаз' in ask('Что ты помнишь обо мне?')
    assert 'джаз' in ask('Что ты обо мне помнишь?')
    assert context(m.rows,'Какую музыку я люблю?')
    assert 'уже' in ask('Запомни, я люблю джаз')
    assert 'Сохранил' in ask('Запомни наш разговор.')
    assert ask('Запомни сегодня слушали джаз').startswith('Запомнил.')
    assert 'несколько' in ask('Забудь про джаз')
    assert ask('Забудь, что я люблю джаз')=='Забыл.'
    assert not history and len(m.rows)==2
    assert intent('Не запоминай, что я люблю лимон') is None
    assert intent('Поясни слово запомни') is None
    assert 'лучше' in ask('Запомни мой пароль 1234')
    assert len(m.rows)==2
    m.update('Поход в горы',m.rows[-1]['id'])
    assert 'горы' in ask('Вспомни поход')
    m.delete(m.rows[-1]['id'])
    assert len(Memory(p).rows)==1
    p.write_text('{')
    assert Memory(p).error
