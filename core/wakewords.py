"""Russian address and end-of-conversation intents. No device actions from transcripts."""
import re
def parse(text,active):
    text=text.strip()
    match=re.match(r'^[\s«"….,!?:-]*(?:(?:эй|привет|слушай|здравствуй|окей|алло|ну|хей)[\s,.!?-]+){0,2}(?:робо|роба|robo)(?=$|[\s,.!?;:—-])',text,re.I)
    if not match and not active:return None
    content=(text[match.end():] if match else text).strip(' «»".,!?—…:-')
    words=' '.join(re.findall('[а-яёa-z0-9]+',content.lower()))
    # A short misheard vocative should never block a request to stop.
    if active and re.fullmatch(r'(?:[а-яёa-z]{1,6} )?(?:стоп|хватит|замолчи)(?: уже| пожалуйста)?',words):
        return ('stop','')
    if words in ('стоп','хватит','всё хватит','все хватит','спасибо хватит','хватит спасибо','пока','до встречи','до свидания','закончи разговор','заверши разговор','конец диалога','замолчи','отдыхай','спасибо пока','всё спасибо','все спасибо','закончим разговор'):
        return ('stop','')
    if not words or (match and words in ('привет','ты здесь','ты тут','ты меня слышишь','отзовись')):
        return ('call','') if match else None
    return ('ask',content)
