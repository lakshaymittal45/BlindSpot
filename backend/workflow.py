from typing import TypedDict,Annotated
from operator import add
import os, json, urllib.request
from langchain_core.tools import tool
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.embeddings import DeterministicFakeEmbedding
from langgraph.graph import StateGraph,START,END
from langgraph.types import Send,interrupt
from pydantic import BaseModel
from typing import Literal
import policy as pol

class Reading(BaseModel):
    value:Literal[0,1]

class State(TypedDict,total=False):
    n:int
    task:str
    options:list
    review:bool
    budget:int
    criticality:float
    seed:int
    method:str
    inbox:Annotated[list,add]
    rows:list
    used:list
    events:list
    spent:int
    p:float
    action:str|None
    scores:dict
    answer:int|None
    rationale:str
    initial:int
    parts:list
    graph:dict
    pairs:list

def build(service,saver):
    @tool
    def retrieve(index:int)->dict:
        """Read the assigned observation by index from a registered source."""
        row=service.read(index)
        if row['kind']=='Document':
            store=InMemoryVectorStore(DeterministicFakeEmbedding(size=16))
            store.add_documents([Document(page_content=str(row['value']))])
            row['value']=int(store.as_retriever().invoke('observation')[0].page_content)
        return row

    def supervise(s):
        return dict(parts=[p.strip() for p in s['task'].split(';') if p.strip()] or [s['task']],
            method='BCAPD',used=[],events=[],spent=0)
    def dispatch(s):
        return [Send('worker',dict(index=i,parts=s['parts'],options=s['options'])) for i in range(s['n'])]
    def worker(job):
        row=retrieve.invoke({'index':job['index']})
        row['scope']=job['parts']
        if os.getenv('BLINDSPOT_LOCAL'):
            from connectors import local
            row['value'],tokens=local(os.environ['BLINDSPOT_LOCAL']).read(row)
            row['usage']={'total_tokens':tokens}
        elif os.getenv('BLINDSPOT_MODEL'):
            from langchain.chat_models import init_chat_model
            model=init_chat_model(os.environ['BLINDSPOT_MODEL'],temperature=0,max_tokens=100,timeout=30,max_retries=0)
            msg=model.with_structured_output(Reading,method='function_calling',include_raw=True).invoke(
                'Extract the reported option index (0 or 1) without changing it. '+json.dumps([job,row]))
            row.update(value=msg['parsed'].value,usage=msg['raw'].usage_metadata)
        return dict(inbox=[row])
    def collect(s):
        rows=sorted(s['inbox'],key=lambda x:x['id'])
        return dict(rows=rows,initial=int(sum(x['value'] for x in rows)>=len(rows)/2))
    def investigate(s):
        return dict(pairs=[[a['id'],b['id'],pol.dependency(a,b)] for a,b in pol.itertools.combinations(s['rows'],2) if a['value']==b['value']])
    def decide(s):
        result=pol.assess(s)

        return result
    def purchase(s):
        return pol.act(s,service)
    def conclude(s):
        reason='Abstained because expected error exceeds review loss.' if s['answer'] is None else (
            'Rejected initial vote after verification.' if s['initial']!=s['answer'] else 'Retained the initial vote.')
        return dict(graph=pol.evidence(s['rows'],s['answer']),rationale=reason+' No eligible check remains with sufficient expected gain within budget.')
    def review(s):
        choice=interrupt('Select an option or abstain.')
        if choice=='skip':choice=None
        return dict(answer=choice,rationale='Human review recorded.',graph=pol.evidence(s['rows'],choice))
    g=StateGraph(State)
    for f in (supervise,worker,collect,investigate,decide,conclude,review):g.add_node(f.__name__,f)
    g.add_edge(START,'supervise')
    g.add_conditional_edges('supervise',dispatch)
    g.add_edge('worker','collect')
    g.add_edge('collect','investigate')
    g.add_edge('investigate','decide')
    routes=dict(trace='provenance',check='consistency',verify='independent',retry='recovery')
    for name in routes.values():
        g.add_node(name,purchase)
        g.add_edge(name,'investigate')
    g.add_conditional_edges('decide',lambda s:routes.get(s['action'],'conclude'))
    g.add_conditional_edges('conclude',lambda s:'review' if s['review'] else END)
    g.add_edge('review',END)
    return g.compile(checkpointer=saver)

def inputs(c):
    return c.model_dump(include={'task','options','budget','n','criticality','seed','review'})


