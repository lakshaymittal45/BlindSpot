"""Paired trials. Only this layer scores against labels."""
from world import Config,generate,FAULTS
from policy import *
import time, json, zipfile, pathlib
import pandas as pd
import numpy as np
from scipy.stats import binomtest

def initial(c,m,service):
    return dict(n=c.n,budget=c.budget,criticality=c.criticality,seed=c.seed,method=m,
                rows=[service.read(i) for i in range(1 if m=='ReAct' else c.n)],spent=0,used=[],events=[])

def trial(c,m,service,label):
    start=time.perf_counter()
    s=initial(c,m,service)
    rows=s['rows']
    if m=='Oracle':s['rows']=update(rows,'trace',list(map(str,label['roots'])),c.n)
    while True:
        s.update(assess(s))
        if not s['action']:break
        s.update(act(s,service))
    elapsed=1000*(time.perf_counter()-start)
    tp=fp=fn=0
    for i,j in itertools.combinations(range(len(rows)),2):
        real=label['roots'][i]==label['roots'][j]
        # retain original source labels even when an observation is replaced
        trace=next((e['result'] for e in s['events'] if e['action']=='trace'),None)
        pred=real if m=='Oracle' else (trace[i]==trace[j] if trace else dependency(rows[i],rows[j])>=.5) if m not in ['Blind','Majority','Weighted','Debate','ReAct'] else False
        tp+=int(pred and real)
        fp+=int(pred and not real)
        fn+=int(real and not pred)
    y=label['truth']
    majority=int(sum(x['value'] for x in service.rows)>=c.n/2)
    return dict(method=m,seed=c.seed,n=c.n,budget=c.budget,fault=c.fault,truth=y,
        prediction=s['answer'],prob=s['p'],correct=int(s['answer']==y),covered=int(s['answer'] is not None),
        wrong_vote=int(majority!=y),accepted_wrong=int(majority!=y and s['answer']==majority),
        brier=(s['p']-y)**2,cost=s['spent'],token_units=sum(FEES[a][1] for a in s['used']),
        calls=len(rows)+len(s['used']),ms=elapsed,tp=tp,fp=fp,fn=fn,actions=' '.join(s['used']))

def replay():
    for i,line in enumerate(open('data/count.jsonl',encoding='utf8')):
        t=json.loads(line)
        for j,e in enumerate(t['fault_effects']):
            if e['changes_answer']:
                yield 'AgentOrchBench',t['task_id']+'/'+e['fault'],t['prompt'],str(t['answer']),str(e['count_under_fault']),i*100+j
    with zipfile.ZipFile('data/tasks.zip') as z:
        for style in ('parallel','sequential','mixture'):
            count=0
            for path in sorted(z.namelist()):
                if '/'+style+'/' not in path or not path.endswith('.json'):continue
                for t in json.loads(z.read(path))['tasks']:
                    v=str(t['final_answer'])
                    if '|' not in v:continue
                    yield 'ToolBench-X',path+'/'+t['id'],t['user_prompt'],v,v.split('|',1)[0]+'|unavailable',count+100*['parallel','sequential','mixture'].index(style)
                    count+=1
                    if count==50:break
                if count==50:break

def runs():
    for seed in range(50):
        for fault in FAULTS:
            c=Config(seed=seed,fault=fault,rate=.7)
            yield 'Core',fault+str(seed),c,*generate(c)
        for n in (5,10,20):
            c=Config(seed=seed,n=n,shared=1,topology=[i%3 for i in range(n)],fault='multiple',rate=.65)
            yield 'Transfer',str(n)+'-'+str(seed),c,*generate(c)
        for b in (0,2,4,6,10):
            c=Config(seed=seed,budget=b,fault='missing',rate=.7)
            yield 'Budget',str(b)+'-'+str(seed),c,*generate(c)
    for suite,key,prompt,good,bad,seed in replay():
        if good==bad:continue
        y=random.Random(seed).randrange(2)
        c=Config(task=prompt[:500],options=(bad,good) if y else (good,bad),seed=seed,fault='hidden')
        service,label=generate(c)
        assert c.options[label['truth']]==good
        yield suite,key,c,service,label

def summary(g):
    a=g.correct.mean()
    n=len(g)
    d=1+3.8416/n
    mid=(a+1.9208/n)/d
    half=1.96*math.sqrt(a*(1-a)/n+.9604/n**2)/d
    tp,fp,fn=g.tp.sum(),g.fp.sum(),g.fn.sum()
    return dict(N=n,accuracy=a,low=mid-half,high=mid+half,coverage=g.covered.mean(),
        risk=1-g.correct.sum()/max(1,g.covered.sum()),recovery=(g.correct*g.wrong_vote).sum()/max(1,g.wrong_vote.sum()),
        wrong_accept=g.accepted_wrong.sum()/max(1,g.wrong_vote.sum()),precision=tp/max(1,tp+fp),
        recall=tp/max(1,tp+fn),f1=2*tp/max(1,2*tp+fp+fn),brier=g.brier.mean(),cost=g.cost.mean(),
        tokens=g.token_units.mean(),calls=g.calls.mean(),ms=g.ms.mean())

if __name__=='__main__':
    pathlib.Path('results').mkdir(exist_ok=True)
    items=[]
    for suite,key,c,service,label in runs():
        for m in METHODS:
            items.append(dict(suite=suite,key=key,**trial(c,m,service,label)))
    df=pd.DataFrame(items)
    df.to_csv('results/trials.csv',index=False)
    out=[]
    for (suite,m),g in df.groupby(['suite','method'],sort=False):
        ref=df[(df.suite==suite)&(df.method=='BCAPD')].set_index('key').correct
        delta=ref-g.set_index('key').correct
        wins=int((delta>0).sum())
        losses=int((delta<0).sum())
        out.append(dict(suite=suite,method=m,**summary(g),wins=wins,losses=losses,
            paired_p=binomtest(wins,wins+losses).pvalue if wins+losses else 1))
    result=pd.DataFrame(out).round(6)
    result.to_csv('results/summary.csv',index=False)
    print(result[result.suite=='Core'].to_string(index=False))

