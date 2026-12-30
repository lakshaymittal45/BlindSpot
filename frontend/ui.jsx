import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ReactFlow,Background,Controls,Position} from '@xyflow/react'
import {ScanEye,Activity,FlaskConical,Play,Download,SlidersHorizontal,Database,Workflow,ShieldCheck,TriangleAlert,ChartColumn,GitBranch,CircleCheck,Loader,Radio} from 'lucide-react'
import '@xyflow/react/dist/style.css'
import './ui.css'
const pct=x=>(100*x).toFixed(1)+'%'
const titles={trace:'Trace upstream sources',verify:'Acquire independent reading',retry:'Re-execute worker',check:'Run consistency check'}
const faults={hidden:'Hidden dependency',missing:'Missing provenance',shared:'Database corruption',conflict:'Independent conflict',duplicate:'Duplicate evidence',schema:'Valid but incorrect',silent:'Silent API fault',stale:'Stale cache',multiple:'Multiple faults',unavailable:'Verification outage',clean:'Clean control'}
function Network({s,mode,running}){
 const rows=s.rows||s.inbox||[],nodes=[],edges=[],groups={}
 function node(id,x,y,main,sub,cls=''){
 nodes.push({id,position:{x,y},data:{label:<div className={'card '+cls}><strong>{main}</strong><span>{sub}</span></div>},targetPosition:Position.Left,sourcePosition:Position.Right})}
 function link(a,b,hot=false){edges.push({id:a+'-'+b,source:a,target:b,animated:running,style:{stroke:hot?'#eb9554':'#899fc4',strokeWidth:1.7}})}
 let mid=(rows.length-1)*37
 if(mode==='Execution'){
 node('start',0,mid,'Supervisor','Dispatch','blue')
 rows.forEach((r,i)=>{node('w'+i,190,i*74,'Worker '+(r.id+1),r.kind);link('start','w'+i);link('w'+i,'p')})
 node('p',380,mid,'Investigator','Link sources','blue')
 node('c',570,mid,'Correlation',s.pairs?.length+' pairs','blue');link('p','c')
 node('d',760,mid,'Decision',s.rationale?'Complete':'Scoring','green');link('c','d')
 ;(s.used||[]).forEach((a,i)=>{node(a,560,mid+100+i*75,a.toUpperCase(),'Verification');link('d',a);link(a,'p')})
 }else{
 rows.forEach((r,i)=>{let key=r.root??('unknown '+i);(groups[key]??=[]).push(i)})
 let h=0
 Object.entries(groups).forEach(([k,ids])=>{
 let hot=ids.length>1
 node('o'+k,0,h+(ids.length-1)*37,k.startsWith('unknown')?'Unresolved':k==='verify'?'Independent':k==='retry'?'Fresh reading':'Origin '+k,ids.length+' path'+(hot?'s':''),hot?'orange':'blue')
 ids.forEach(i=>{let r=rows[i];node('w'+i,221,h,'W'+(r.id+1)+' · '+r.kind,'Trust '+pct(r.reliability));link('o'+k,'w'+i,hot)
 node('v'+i,442,h,s.options[r.value],r.age+'h old',hot?'orange':'');link('w'+i,'v'+i,hot);link('v'+i,'d',hot);h+=74})})
 node('d',660,mid,s.rationale?s.options[s.answer]||'Abstain':'Evaluating',s.p==null?'Gathering':pct(Math.max(s.p,1-s.p))+' support','green')
 }
 return <ReactFlow key={mode+nodes.length+Object.keys(groups).join()} fitView fitViewOptions={{padding:.08}} minZoom={.15} nodes={nodes} edges={edges} nodesConnectable={false} nodesDraggable={false}><Background color="#cad3e2" gap={16}/><Controls showInteractive={false}/></ReactFlow>
}
function Lab(){
 const [cfg,set]=useState(),[s,state]=useState({}),[tab,select]=useState('Live lab'),[data,results]=useState([]),[mode,view]=useState('Provenance'),[run,busy]=useState(false),[id,key]=useState(''),[err,error]=useState(''),[pending,review]=useState(false),[suite,change]=useState('Core')
 async function start(c,animate=true){
 busy(true);error('');review(false);state({})
 try{
 const res=await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(c)})
 if(!res.ok)throw Error('Check the agent count, shared group and budget.')
 const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
 let buf=''
 while(true){let {done,value}=await reader.read();if(done)break
 buf+=value;let lines=buf.split('\n');buf=lines.pop()
 for(let line of lines){let x=JSON.parse(line);if(x.error)throw Error(x.error);key(x.id)
 if(x.state){state(x.state);if(animate)await new Promise(r=>setTimeout(r,170))}
 if(x.done)review(x.pending)}}
 }catch(e){error(e.message)}finally{busy(false)}}
 useEffect(()=>{fetch('/api/settings').then(r=>r.json()).then(x=>{set(x.defaults);start(x.defaults,false)});fetch('/api/results').then(r=>r.json()).then(results)},[])
 if(!cfg)return <p>Loading console…</p>
 const update=(k,v)=>set({...cfg,[k]:v,...(k==='n'?{shared:Math.min(v,cfg.shared)}:{})})
 const field=(k,l,min,max,step=1)=><label>{l}<input type="number" min={min} max={max} step={step} value={cfg[k]} onChange={e=>update(k,+e.target.value)}/></label>
 let roots=s.events?.find(e=>e.action==='trace')?.result||s.inbox?.map(x=>x.root),cluster=Math.max(0,...(roots||[]).filter(x=>x!=null).map(x=>roots.filter(y=>y===x).length))
 const exportLog=()=>{let a=document.createElement('a');a.download='blindspot-'+id+'.json';a.href=URL.createObjectURL(new Blob([JSON.stringify({id,state:s},null,2)]));a.click();URL.revokeObjectURL(a.href)}
 return <><header><div className="brand"><ScanEye size={30}/>BlindSpot <em>AI</em></div>{['Live lab','Experiments'].map((t,i)=><button className={tab===t?'active':''} onClick={()=>select(t)} key={t}>{i?<ChartColumn/>:<Activity/>}{t}</button>)}<span className="status"><i/> {run?'Processing':'Local session'}</span></header>
 <main>{tab==='Live lab'?<>
 <div className="title"><div><small>WORKSPACE / SIMULATION</small><h1>Correlated failure lab</h1></div><button disabled={!s.rationale} onClick={exportLog}><Download/>Export run</button></div>
 <section><aside><h3><SlidersHorizontal/>Scenario</h3>
 <label>Test question<input value={cfg.task} onChange={e=>update('task',e.target.value)}/></label>
 <label>Fault injection<select value={cfg.fault} onChange={e=>update('fault',e.target.value)}>{Object.entries(faults).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <div className="grid">{field('n','Workers',3,20)}{field('shared','Shared root',1,cfg.n)}{field('seed','Seed',0,10000000)}{field('criticality','Criticality',.5,5,.5)}</div>
 {['rate','budget'].map(k=><label key={k}><b>{k==='rate'?pct(cfg.rate):cfg.budget+' cr'}</b>{k==='rate'?'Fault probability':'Verification budget'}<input type="range" min="0" max={k==='rate'?1:40} step={k==='rate'?.05:1} value={cfg[k]} onChange={e=>update(k,+e.target.value)}/></label>)}
 <label><input type="checkbox" checked={cfg.review} onChange={e=>update('review',e.target.checked)}/> Require human review</label>
 <button className="primary" disabled={run} onClick={()=>start(cfg)}>{run?<Loader/>:<Play/>}{run?'Running…':'Run simulation'}</button>{err&&<p>{err}</p>}</aside>
 <article><div className="metrics">{[['Initial vote',s.options?.[s.initial]],['BCAPD decision',s.rationale?(s.options[s.answer]||'Abstain'):'…'],['Model support',s.p!=null?pct(Math.max(s.p,1-s.p)):'—'],['Budget used',(s.spent||0)+' / '+(s.budget??cfg.budget)+' cr']].map(([l,v])=><div key={l}><small>{l}</small><strong>{v??'—'}</strong></div>)}</div>
 <div className="panel"><h3><GitBranch/>Evidence map <span className="switch">{['Provenance','Execution'].map(t=><button key={t} onClick={()=>view(t)} className={mode===t?'on':''}>{t}</button>)}</span></h3>
 <div className="map">{s.inbox?.length>0&&<Network s={s} running={run} mode={mode}/>}</div>
 <footer>{cluster>1?<><TriangleAlert/> {cluster} initial workers share one upstream source</>:<><Radio/> Shared origin unconfirmed</>}</footer></div>
 <div className="panel log"><h3><Workflow/>Verification trail</h3>{s.events?.map(e=><div key={e.action}><CircleCheck/>{titles[e.action]} {e.worker!=null?'W'+(e.worker+1):''}<span>{e.result==null?'Unavailable':e.action==='trace'?new Set(e.result).size+' roots':s.options[e.result]}</span><b>{e.cost} cr</b></div>)}<p>{s.rationale}</p>
 {pending&&<div>Review decision{[...s.options,'Abstain'].map((v,i)=><button key={i} onClick={async()=>{let r=await fetch('/api/runs/'+id+'/'+(i===2?'skip':i),{method:'POST'});if(r.ok){state(await r.json());review(false)}}}>{v}</button>)}</div>}</div></article></section></>:<>
 <div className="title"><div><small>EVALUATION / PAIRED TRIALS</small><h1>Policy comparison</h1></div><a href="/api/trials"><Download/>Trial dataset</a></div>
 <div className="panel bench"><h3><FlaskConical/>Experiment suite<select value={suite} onChange={e=>change(e.target.value)}>{[...new Set(data.map(x=>x.suite))].map(t=><option key={t}>{t}</option>)}</select></h3>
 <p>Simulation and controlled answer replay · Abstentions count as misses · Cost in verification credits</p>
 <table><thead><tr>{['Policy','Accuracy','Coverage','Recovery','Brier','Cost','Trials'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{data.filter(x=>x.suite===suite).map(x=><tr key={x.method}><td>{x.method}</td><td><div className="bar"><i style={{width:pct(x.accuracy)}}/></div>{pct(x.accuracy)}</td><td>{pct(x.coverage)}</td><td>{pct(x.recovery)}</td><td>{(+x.brier).toFixed(3)}</td><td>{(+x.cost).toFixed(2)}</td><td>{x.N}</td></tr>)}</tbody></table></div></>}</main></>}
createRoot(document.getElementById('root')).render(<Lab/>)

