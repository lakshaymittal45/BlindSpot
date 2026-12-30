import json
import pytest
from fastapi.testclient import TestClient
from server import app
from world import *
from policy import *
from evaluate import trial,initial
from workflow import inputs

client=TestClient(app)

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for k in ('BLINDSPOT_ENDPOINT','BLINDSPOT_MODEL','REDIS_URL','DATABASE_URL'):
        monkeypatch.delenv(k,raising=False)

@pytest.mark.parametrize('fault',FAULTS)
def test_budget(fault):
    for b in (0,1,4,8,40):
        c=Config(fault=fault,budget=b)
        w,y=generate(c)
        for m in METHODS:
            r=trial(c,m,w,y)
            assert r['cost']<=b
            actions=r['actions'].split()
            assert len(actions)==len(set(actions))<=4
            assert 0<=r['prob']<=1

def test_uncertainty():
    c=Config(fault='missing')
    w,y=generate(c)
    assert 0<dependency(*w.rows[:2])<1
    assert not {'truth','roots','fault','topology'} & inputs(c).keys()
    assert w.buy('trace') is None

def test_recovery():
    c=Config()
    w,l=generate(c)
    s=initial(c,'BCAPD',w)
    s.update(assess(s))
    s['action']='retry'
    after=act(s,w)
    assert sum(a!=b for a,b in zip(s['rows'],after['rows']))==1
    assert trial(c,'BCAPD',w,l)['correct']==1
    assert trial(c,'Majority',w,l)['correct']==0

def test_down():
    w,y=generate(Config(fault='unavailable'))
    assert w.buy('verify') is None
    s=initial(Config(),'BCAPD',w)
    s.update(assess(s))
    s['action']='verify'
    assert act(s,w)['spent']==4 and act(s,w)['rows']==s['rows']

def run(body):
    resp=client.post('/api/run',json=body)
    assert resp.status_code==200
    events=list(map(json.loads,resp.text.splitlines()))
    assert events[-1]['done']
    return events[-1]['id'],events[-2]['state']

def test_stream():
    key,s=run({})
    assert s['initial']==0 and s['answer']==1
    assert s['used']==['trace','verify','retry']
    assert 'Decision' in s['graph']['affected']['Origin 0']
    assert client.get('/api/runs/'+key).json()['state']['spent']==8

@pytest.mark.parametrize('value',['skip','0','1'])
def test_human(value):
    key,s=run({'review':True})
    path='/api/runs/'+key
    assert client.get(path).json()['pending']
    assert client.post(path+'/'+value).json()['answer']==(None if value=='skip' else int(value))
    assert client.post(path+'/1').status_code==409

def test_invalid():
    for data in [dict(budget=-1),dict(shared=8),dict(topology=[0]),dict(fault='oops')]:
        assert client.post('/api/run',json=data).status_code==422

def test_replay():
    for f in FAULTS:
        a,b=generate(Config(fault=f))
        x,y=generate(Config(fault=f))
        assert a.probes==x.probes and b==y
        assert [r['value'] for r in a.rows]==[r['value'] for r in x.rows]

def test_results():
    import csv
    with open('results/trials.csv') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==1205*len(METHODS)
    assert all(int(r['cost'])<=int(r['budget']) for r in rows)



def test_batch():
    r=client.post('/api/batch',json=dict(task='Shipment A?;Shipment B?',budget=7)).json()
    assert len(r)==2 and sum(x['state']['spent'] for x in r)<=7
    assert r[0]['id']!=r[1]['id']

def test_remote(monkeypatch):
    from connectors import Remote
    monkeypatch.setenv('BLINDSPOT_ENDPOINT','http://localhost/dummy')
    def fixture(self,action,index):
        if action=='trace':return ['upstream']*4+['separate']
        return dict(value=int(action!='read' or index==4),tag='a' if index!=4 else 'b')
    monkeypatch.setattr(Remote,'fetch',fixture)
    _,s=run({})
    assert all(x['kind']=='API' for x in s['inbox'])
    assert s['answer']==1
