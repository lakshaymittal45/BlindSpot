"""Generate observations behind a narrow read-only service boundary."""
from random import Random
from datetime import datetime,timezone
import sqlite3
from pydantic import BaseModel, Field, model_validator

FAULTS=['shared','stale','silent','schema','duplicate','hidden','conflict','multiple','missing','unavailable','clean']
class Config(BaseModel):
    task:str=Field('Is shipment A17 cleared?',min_length=1,max_length=500)
    options:tuple[str,str]=('Hold','Cleared')
    n:int=Field(5,ge=3,le=20)
    shared:int=Field(4,ge=1,le=20)
    fault:str='hidden'
    seed:int=Field(7,ge=0,le=10000000)
    rate:float=Field(1,ge=0,le=1)
    budget:int=Field(8,ge=0,le=40)
    criticality:float=Field(1,ge=.5,le=5)
    review:bool=False
    topology:list[int]|None=None
    @model_validator(mode='after')
    def valid(self):
        if self.fault not in FAULTS or self.shared>self.n or (self.topology is not None and len(self.topology)!=self.n) or len(set(self.options))!=2:
            raise ValueError('Invalid source configuration')
        return self

def generate(c):
    r=Random(c.seed)
    truth=r.randrange(2)
    f=c.fault
    roots=c.topology or ([0]*c.shared+list(range(c.shared,c.n)))
    if f=='conflict' and not c.topology: roots=list(range(c.n))
    bad=r.random()<c.rate and f!='clean'
    records={}
    for root in sorted(set(roots)):
        records[root]=truth ^ (bad if root==roots[0] else ((f=='multiple' and bad and root==roots[-1]) or r.random()<.09))
    if f=='clean': records=dict.fromkeys(roots,truth)
    rows=[]
    for i,k in enumerate(roots):
        visible=f in ['shared','clean','duplicate','conflict']
        tag=None if f=='missing' else (f'rev-{k}' if f!='hidden' or r.random()<.88 else f'x{i}')
        rows.append(dict(id=i,value=records[k],kind=['API','DB','Document','Tool'][i%4],
            root=str(k) if visible else None,tag=tag,age=96 if f=='stale' and k==roots[0] else 1,
            reliability=round(r.uniform(.79,.9),3),stamp=datetime.now(timezone.utc).isoformat()))
    probes={'trace':None if f=='missing' else list(map(str,roots)),
            'check':int(truth^(r.random()<.23)),
            'verify':int(truth^(r.random()<.05)),
            'retry':int(truth^(r.random()<.12))}
    if f=='unavailable': probes.update(verify=None,retry=None,check=None)
    if f=='silent' and bad: probes['retry']=records[roots[0]]
    if f=='schema' and bad: probes['check']=records[roots[0]]
    return Service(rows,probes),dict(truth=truth,roots=roots)

class Service:
    def __init__(self,rows,probes):
        self.rows,self.probes=rows,probes
    def read(self,i):
        row=self.rows[i].copy()
        if row['kind']=='DB':
            with sqlite3.connect(':memory:') as db:
                db.execute('create table cache(v integer)')
                db.execute('insert into cache values (?)',(row['value'],))
                row['value']=db.execute('select v from cache').fetchone()[0]
        return row
    def buy(self,action,index=None):
        return self.probes[action]

