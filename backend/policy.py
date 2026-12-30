"""Bounded two-candidate inference. No access to evaluator labels."""
import math, itertools, random
import networkx as nx

# credits = API fee + token allowance / 100
FEES={'trace':(.5,50),'check':(1,100),'verify':(3,100),'retry':(2,100)}
COST={a:int(f+t/100) for a,(f,t) in FEES.items()}
QUALITY={'check':.77,'verify':.95,'retry':.88}
METHODS=['BCAPD','Majority','Weighted','ReAct','Debate','Random','Static','Blind','Oracle','No trace','No weighting','Fixed','No retry']

def dependency(a,b):
    if a['root'] is not None and b['root'] is not None: return float(a['root']==b['root'])
    if a['tag'] and a['tag']==b['tag']: return .72
    return .22 if not a['tag'] or not b['tag'] else .08

def weight(row):
    q=.5+(row['reliability']-.5)*math.exp(-row['age']/60)
    return math.log(q/(1-q))

def estimate(rows,blind=False):
    z=0
    for a in rows:
        size=1 if blind else 1+sum(dependency(a,b) for b in rows if b!=a)
        z+=(2*a['value']-1)*weight(a)/size
    return 1/(1+math.exp(-z))

def loss(p,k):
    return min(.2,k*min(p,1-p))+.15*k*p*(1-p)

def update(rows,a,v,n):
    if v is None:return rows
    if a=='trace':return [dict(x,root=v[i]) if i<n and x['kind']!='retry' else x for i,x in enumerate(rows)]
    sample=dict(id=len(rows),kind=a,root=a,value=v,reliability=QUALITY[a],age=0,tag=a)
    if a=='retry':
        i=target(rows,n)
        return [dict(sample,id=i,previous=x['value']) if j==i else x for j,x in enumerate(rows)]
    return rows+[sample]

def target(rows,n):
    return max(range(n),key=lambda i:sum(dependency(rows[i],b) for b in rows[:n] if b!=rows[i])+rows[i]['age']/100)

def plan(s):
    rows,m,n,k=s['rows'],s['method'],s['n'],s['criticality']
    blind=m in ('Blind','No weighting')
    p=estimate(rows,blind)
    votes=sum(x['value'] for x in rows)/len(rows)
    if m in ['Majority','Weighted','Debate','ReAct']:
        if m=='Weighted': votes=sum(x['value']*x['reliability'] for x in rows)/sum(x['reliability'] for x in rows)
        if m=='Debate':
            for _ in range(2):
                ballots=[int((2*x['value']-1)*weight(x)+2*(2*votes-1)>=0) for x in rows]
                votes=sum(ballots)/len(rows)
        if m=='ReAct': votes=estimate(rows,True)
        return votes,('check' if m=='ReAct' and not s['used'] and s['budget']>=2 else None),{}
    scores={}
    for a,cost in COST.items():
        if cost>s['budget']-s['spent'] or a in s['used']:continue
        if a=='retry' and (m=='No retry' or votes in (0,1)):continue
        if a=='trace':
            if m in ('Blind','No trace') or all(x['root'] is not None for x in rows):continue
            groups=[x['tag'] or 'unknown' for x in rows[:n]]
            chance=max((dependency(x,y) for x,y in itertools.combinations(rows[:n],2)),default=0)
            cases=[(chance,groups),(1-chance,list(range(n)))]
        else:
            q=QUALITY[a]
            pos=q*p+(1-q)*(1-p)
            cases=[(pos,1),(1-pos,0)]
        future=sum(prob*loss(estimate(update(rows,a,v,n),blind),k) for prob,v in cases)
        # A quadratic loss for unresolved common-cause edges gives tracing option value.
        residual=0
        if a=='trace' and not blind:
            residual=.6*k*sum(d*(1-d) for x,y in itertools.combinations(rows[:n],2)
                if x['value']==y['value'] for d in [dependency(x,y)])/math.comb(n,2)
        scores[a]=round((loss(p,k)+residual-future)/cost,8)
    action=max(scores,key=scores.get,default=None)
    if m=='Random' and scores:action=random.Random(s['seed']+s['spent']).choice(sorted(scores))
    elif m in ('Static','Fixed'):
        order=['trace','verify'] if m=='Static' else ['check','verify','retry']
        action=next((a for a in order if a in scores),None)
    elif action and scores[action]<=.0005:action=None
    return p,action,scores

def assess(s):
    p,a,scores=plan(s)
    answer=int(p>=.5)
    if s['method'] not in ['Majority','Weighted','ReAct','Debate'] and s['criticality']*min(p,1-p)>.2:answer=None
    return dict(p=p,action=a,scores=scores,answer=answer)

def act(s,service):
    a=s['action']
    v=service.buy(a,target(s['rows'],s['n']) if a=='retry' else None)
    event=dict(action=a,cost=COST[a],before=s['p'],scores=s['scores'],result=v)
    if a=='retry':event['worker']=target(s['rows'],s['n'])
    return dict(rows=update(s['rows'],a,v,s['n']),used=s['used']+[a],spent=s['spent']+COST[a],events=s['events']+[event])

def evidence(rows,answer):
    g=nx.DiGraph()
    for x in rows:
        i=str(x['id'])
        root='Origin '+(str(x['root']) if x['root'] is not None else '?'+i)
        tool=x['kind']+' '+i
        claim='Claim '+i
        g.add_edge(root,tool,relation='derived from',probability=1 if x['root'] is not None else None)
        g.add_edge(tool,'Worker '+i,relation='retrieved from')
        g.add_edge('Worker '+i,claim,relation='depends on')
        g.add_edge(claim,'Decision',relation='depends on' if answer is None else ('corroborates' if x['value']==answer else 'contradicts'))
    for a,b in itertools.combinations(rows,2):
        d=dependency(a,b)
        if d:g.add_edge('Claim '+str(a['id']),'Claim '+str(b['id']),relation='shares upstream source' if d==1 else 'potentially correlated with',probability=d)
    return dict(edges=[dict(source=u,target=v,**d) for u,v,d in g.edges(data=True)],
        affected={v:sorted(nx.descendants(g,v)) for v in g if v.startswith('Origin')})


