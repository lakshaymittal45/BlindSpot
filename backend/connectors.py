"""Optional live source contract. Never use simulated probes for live input."""
from urllib.parse import urlencode
from urllib.request import urlopen
import json
from datetime import datetime,timezone
from functools import lru_cache
from typing import Literal
from pydantic import BaseModel, Field, TypeAdapter

class Record(BaseModel):
    value:Literal[0,1]
    reliability:float=Field(.75,gt=.5,lt=1)
    age:float=Field(0,ge=0)
    root:str|None=None
    tag:str|None=None

class Remote:
    def __init__(self,url,c):
        self.url=url
        self.c=c
    def fetch(self,**params):
        query=urlencode(dict(task=self.c.task,n=self.c.n,**params))
        with urlopen(self.url+'?'+query,timeout=5) as resp:
            return json.loads(resp.read(16384))
    def read(self,i):
        record=Record.model_validate(self.fetch(action='read',index=i))
        return dict(record.model_dump(),id=i,kind='API',stamp=datetime.now(timezone.utc).isoformat())
    def buy(self,action,index=None):
        try:
            v=self.fetch(action=action,index=index if index is not None else '')
            if action=='trace':
                roots=TypeAdapter(list[str]).validate_python(v)
                return roots if len(roots)==self.c.n else None
            return Record.model_validate(v).value
        except (OSError,ValueError):return None

@lru_cache(maxsize=2)
def local(name):
    from backbones import Extractor
    return Extractor(name)

