"""Offline fixtures only. No account or real usage required."""
import httpx,json,tempfile,time
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from astra import Cloud,CloudError,MODEL,conversation,response_text,PERMISSION
with tempfile.TemporaryDirectory() as d:
    c=Cloud(Path(d)/'profile')
    url=urlsplit(c.start())
    q=parse_qs(url.query)
    assert url.hostname=='auth.openai.com' and q['code_challenge_method']==['S256']
    assert not c.accept('/auth/callback?state=bad&code=x') and c.pending
    assert not c.accept('/auth/callback?state='+q['state'][0]+'&error=access_denied') and not c.pending
    c.store(dict(client_id='fixture',scope=PERMISSION,access_token='example',refresh_token='refresh',expires=time.time()+300))
    assert c.path.stat().st_mode&0o777==0o600
    sent=[]
    def mock(request):
        if request.url.path=='/v1/models':
            return httpx.Response(200,json={'models':[dict(visibility='list',slug=MODEL)]})
        if request.url.path.endswith('revoke'):return httpx.Response(200)
        sent.append(json.loads(request.content))
        return httpx.Response(200,text='data: {"type":"response.output_text.delta","delta":"Привет"}\n\ndata: {"type":"response.completed"}\n\n')
    c.client=httpx.Client(transport=httpx.MockTransport(mock))
    c.catalog()
    c.select('hybrid')
    def worker(req):
        if 'say' in req:return {'reply':req['say']}
        if req.get('route'):return dict(cloudText='Вопрос',quotes=['Тема'])
        return dict(reply='Локально')
    req=dict(text='Вопрос',history=['hidden'],notes=['hidden'],petcat={'hidden':1})
    assert conversation(c,req,worker,lambda:False)['remote']
    assert 'hidden' not in str(sent) and sent[0]['store']==False and sent[0]['stream']
    assert conversation(c,req,lambda _:dict(settingRequest=True),lambda:False)['settingRequest']
    assert len(sent)==1
    c.client=httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(429)))
    assert conversation(c,req,worker,lambda:False)['reply']=='Локально'
    c.select('astra')
    assert conversation(c,req,worker,lambda:False)['error']=='astra'
    c.select('local')
    assert conversation(c,req,worker,lambda:False)['reply']=='Локально'
    c.client=httpx.Client(transport=httpx.MockTransport(mock))
    c.logout()
    assert 'access_token' not in c.profile and not c.state()['cloudConnected']
    try:response_text(['data: {"type":"response.output_text.delta","delta":"Привет"}'],lambda:False)
    except CloudError:pass
    else:raise AssertionError()
print('offline auth guard, streaming, isolation, local/hybrid/strict, logout OK')
