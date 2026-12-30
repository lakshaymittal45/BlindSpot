"""Fetch the public benchmark inputs and optional CPU models."""
from pathlib import Path
import urllib.request,shutil
base='https://huggingface.co/'
data=Path('data')
data.mkdir(exist_ok=True)
def get(path,name):
    target=data/name
    if target.exists():return
    tmp=target.with_suffix(target.suffix+'.part')
    with urllib.request.urlopen(base+path,timeout=120) as resp,tmp.open('wb') as file:
        shutil.copyfileobj(resp,file)
    tmp.replace(target)
get('datasets/Sajib-006/AgentOrchBench/resolve/main/data/count.jsonl','count.jsonl')
get('datasets/Foreverskyou/ToolBench-X/resolve/main/tasks.zip','tasks.zip')
for repo in ['HuggingFaceTB/SmolLM2-135M-Instruct','onnx-community/Qwen2.5-0.5B-Instruct']:
    for file in ['tokenizer.json','onnx/model_quantized.onnx']:
        get(repo+'/resolve/main/'+file,repo.split('/')[1]+'-'+file.split('/')[-1])

