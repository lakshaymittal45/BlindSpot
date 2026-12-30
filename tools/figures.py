from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
out=Path('document/figures')
out.mkdir(parents=True,exist_ok=True)
navy='#162945'
teal='#087868'
blue='#405bc2'
orange='#bc5524'
plt.rcParams.update({'font.size':11,'text.color':navy,'axes.labelcolor':navy,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.grid':True,'grid.alpha':.17,'axes.axisbelow':True,'xtick.color':navy,'ytick.color':navy})
def save(name):
    plt.savefig(out/(name+'.png'),bbox_inches='tight',dpi=200,pad_inches=.15)
    plt.close()
def flow(name,texts,extra=None):
    fig,ax=plt.subplots(figsize=(10,4.25))
    ax.axis('off')
    ax.set(xlim=(-.51,2.51),ylim=(-.5,2.5))
    path=[(0,2),(1,2),(2,2),(2,1),(1,1),(0,1),(0,0),(1,0),(2,0)]
    for i,(title,sub) in enumerate(texts):
        x,y=path[i]
        c=[navy,blue,teal][i//3]
        ax.add_patch(FancyBboxPatch((x-.407,y-.33),.814,.66,boxstyle='round,pad=.017,rounding_size=.055',facecolor=c,edgecolor='none'))
        ax.text(x,y+.09,title,ha='center',va='center',color='white',weight='bold',fontsize=12)
        ax.text(x,y-.125,sub,ha='center',va='center',color='white',fontsize=10)
        if i:
            a,b=path[i-1]
            dx=.422*(x-a)
            dy=.345*(y-b)
            ax.annotate('',(x-dx,y-dy),(a+dx,b+dy),arrowprops=dict(arrowstyle='-|>',lw=1.8,color=navy,mutation_scale=13))
    if extra:
        ax.annotate('',(1.43,2),(1.43,1),arrowprops=dict(arrowstyle='-|>',color=orange,lw=2))
        ax.text(1.39,1.48,extra,ha='right',va='center',fontsize=10,weight='bold',color=orange)
    save(name)
flow('architecture',[('React console','Configure a trial'),('FastAPI','Validate and stream'),('Supervisor','Split and allocate'),('Worker pool','Parallel LangGraph calls'),('LangChain tools','Read observations'),('Provenance','Compare origin tags'),('BCAPD','Score affordable actions'),('Decision','Accept or refer'),('Persistent audit','SQLite and exports')])
flow('control',[('State','Claims and budget'),('Estimate','Discount shared roots'),('Propose','Unused checks'),('Rank','Expected gain / credit'),('Buy if useful','Update and debit'),('Stop','No eligible action'),('Threshold','Error loss vs review'),('Route','Accept or abstain'),('Checkpoint','Optional human review')],'If purchased, repeat')
flow('experiment',[('Seed and topology','Sample upstream values'),('Fault injection','Produce read services'),('Observation boundary','Hide answer key'),('Matched trials','Reuse frozen service'),('Policy runner','13 decision rules'),('Prediction log','Answer and costs'),('Evaluator','Join withheld labels'),('Statistics','Pair by trial identifier'),('Artifacts','CSV, charts and report')])
flow('sources',[('Source record','Timestamp and trust'),('Adapter','API, DB, file or tool'),('Worker claim','Binary assertion'),('Pair comparison','Shared tags and age'),('Origin inquiry','Purchase root labels'),('Graph update','Reweight the cluster'),('Impact analysis','Reachable claims'),('Retry target','Replace one reading'),('Audit trail','Retain original votes')])
d=pd.read_csv('results/trials.csv')
s=pd.read_csv('results/summary.csv')
core=s[s.suite=='Core']
fig,ax=plt.subplots(figsize=(9,4.6))
a=core.iloc[:9].iloc[::-1]
ax.barh(a.method,100*a.accuracy,color=[teal if v=='BCAPD' else blue if v!='Static' else orange for v in a.method],height=.65)
ax.errorbar(a.accuracy*100,a.method,xerr=np.array([a.accuracy-a.low,a.high-a.accuracy])*100,fmt='none',ecolor=navy,capsize=3)
for i,v in enumerate(a.accuracy):ax.text(v*100+5.3,i,f'{v:.1%}',va='center')
ax.set(xlim=(0,100),xlabel='Correct decisions per 100 trials  •  Wilson 95% intervals')
save('accuracy')
fig,axs=plt.subplots(1,2,figsize=(10,3.7))
for method,c in zip(['BCAPD','Static','Majority'],[teal,orange,blue]):
    g=d[(d.suite=='Budget')&(d.method==method)].groupby('budget').correct.mean()
    axs[0].plot(g.index,g*100,'o-',label=method,color=c)
    h=d[(d.suite=='Core')&(d.method==method)]
    x=[];y=[]
    for t in np.arange(.5,1,.01):
        u=h[np.maximum(h.prob,1-h.prob)>=t]
        if len(u):
            x.append(len(u)/len(h))
            y.append(((u.prob>=.5)!=u.truth).mean())
    axs[1].plot(x,y,color=c,label=method,linewidth=2,marker='.',ms=3)
axs[0].legend(frameon=False)
axs[0].set(xlabel='Credit limit',ylabel='Accuracy (%)',title='Missing lineage')
axs[1].set(xlabel='Coverage',ylabel='Conditional error',title='Core support threshold sweep')
plt.tight_layout()
save('tradeoff')
fig,ax=plt.subplots(figsize=(8,3.2))
ax.plot([0,1,5,8],[13.9034,50.6513,95.1223,99.3635],'o-',lw=2.5,color=teal)
for a,b,t in [(0,13.9,'Initial vote'),(1,50.65,'Trace'),(5,95.12,'Verify'),(8,99.36,'Retry')]:ax.text(a+.12,b-7,t,fontsize=11)
ax.axhline(80,ls='--',color=orange)
ax.axhline(20,ls='--',color=orange)
ax.set(xlim=(-.2,9.2),ylim=(0,105),xlabel='Cumulative verification credits',ylabel='Support for Cleared (%)')
save('walkthrough')

