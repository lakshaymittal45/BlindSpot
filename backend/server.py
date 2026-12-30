from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
import sqlite3,uuid,json,csv,os
from typing import Literal
from connectors import Remote
from workflow import build,inputs
from world import Config,generate,FAULTS

app=FastAPI(title='BlindSpot AI')
saver=SqliteSaver(sqlite3.connect(os.getenv('BLINDSPOT_DB','data/runs.sqlite'),check_same_thread=False))

def config(key):
    return {'configurable':{'thread_id':str(key)}}

def archive(key,state):
    payload=json.dumps(state)
    if os.getenv('DATABASE_URL'):
        import psycopg
        with psycopg.connect(os.environ['DATABASE_URL']) as db:
            db.execute('CREATE TABLE IF NOT EXISTS blindspot_runs(id text primary key, payload jsonb)')
            db.execute('INSERT INTO blindspot_runs VALUES (%s,%s) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',(key,payload))
    if os.getenv('REDIS_URL'):
        import redis
        redis.Redis.from_url(os.environ['REDIS_URL']).setex('run:'+key,3600,payload)

@app.get('/api/settings')
def settings():
    return dict(faults=FAULTS,defaults=Config().model_dump(),external=bool(os.getenv('BLINDSPOT_ENDPOINT')))

@app.get('/api/results')
def results():
    with open('results/summary.csv') as file:return list(csv.DictReader(file))

@app.get('/api/trials')
def trials():return FileResponse('results/trials.csv',filename='trials.csv')

@app.post('/api/run')
def run(c:Config):
    key=str(uuid.uuid4())
    url=os.getenv('BLINDSPOT_ENDPOINT')
    service=Remote(url,c) if url else generate(c)[0]
    graph=build(service,saver)
    def stream():
        try:
            for state in graph.stream(inputs(c),config(key),stream_mode='values'):
                if '__interrupt__' in state:continue
                yield json.dumps(dict(id=key,state=state))+'\n'
            archive(key,state if not c.review else graph.get_state(config(key)).values)
            yield json.dumps(dict(id=key,done=True,pending=c.review))+'\n'
        except Exception as e:
            yield json.dumps(dict(error=type(e).__name__))+'\n'
    return StreamingResponse(stream(),media_type='application/x-ndjson')

@app.post('/api/batch')
def batch(c:Config):
    # Split a compound request into independently checkpointed questions.
    from concurrent.futures import ThreadPoolExecutor
    parts=[x.strip() for x in c.task.split(';') if x.strip()]
    if not parts or len(parts)>8:raise HTTPException(422,'Supply one to eight questions')
    def solve(item):
        i,part=item
        sub=c.model_copy(update=dict(task=part,budget=c.budget//len(parts)+int(i<c.budget%len(parts)),seed=c.seed+i))
        url=os.getenv('BLINDSPOT_ENDPOINT')
        graph=build(Remote(url,sub) if url else generate(sub)[0],saver)
        key=str(uuid.uuid4())
        graph.invoke(inputs(sub),config(key))
        snapshot=graph.get_state(config(key))
        archive(key,snapshot.values)
        return dict(id=key,state=snapshot.values,pending=bool(snapshot.next))
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(solve,enumerate(parts)))

@app.get('/api/runs/{key}')
def history(key:uuid.UUID):
    snap=build(None,saver).get_state(config(key))
    if not snap.values:raise HTTPException(404)
    return dict(state=snap.values,pending=bool(snap.next))

@app.post('/api/runs/{key}/{choice}')
def review(key:uuid.UUID,choice:Literal['0','1','skip']):
    g=build(None,saver)
    if 'review' not in g.get_state(config(key)).next:raise HTTPException(409)
    result=g.invoke(Command(resume=int(choice) if choice!='skip' else 'skip'),config(key))
    archive(str(key),result)
    return result

app.mount('/',StaticFiles(directory='web',html=True))


