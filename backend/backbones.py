"""CPU-only constrained, single-token source extraction study."""
import numpy as np, onnxruntime as rt, time, csv
from tokenizers import Tokenizer
from evaluate import trial,Config,generate

class Extractor:
    def __init__(self,name):
        path='data/'+name+'-'
        self.tok=Tokenizer.from_file(path+'tokenizer.json')
        if hasattr(self.tok,'compile'):self.tok=self.tok.compile()
        opt=rt.SessionOptions()
        opt.intra_op_num_threads=3
        self.session=rt.InferenceSession(path+'model_quantized.onnx',opt,providers=['CPUExecutionProvider'])
    def read(self,row):
        message=f"Read this {row['kind']} record. Shipment A17 clearance flag = {row['value']}. Return the flag digit only."
        prompt='<|im_start|>user\n'+message+'<|im_end|>\n<|im_start|>assistant\n'
        ids=np.array([self.tok.encode(prompt,add_special_tokens=False).ids],dtype=np.int64)
        feed=dict(input_ids=ids,attention_mask=np.ones_like(ids),position_ids=np.arange(ids.size,dtype=np.int64)[None,:])
        for x in self.session.get_inputs():
            if x.name.startswith('past_key_values'):
                feed[x.name]=np.zeros((1,x.shape[1],0,x.shape[3]),np.float32)
        logits=self.session.run(['logits'],feed)[0][0,-1]
        digits=[self.tok.encode(d,add_special_tokens=False).ids[-1] for d in '01']
        return int(np.argmax(logits[digits])),ids.size+1

if __name__=='__main__':
    output=[]
    for name in ('SmolLM2-135M-Instruct','Qwen2.5-0.5B-Instruct'):
        model=Extractor(name)
        for seed in range(10):
            c=Config(seed=seed,rate=.7)
            w,label=generate(c)
            good=tokens=0
            start=time.perf_counter()
            for row in w.rows:
                result,size=model.read(row)
                good+=result==row['value']
                row['value']=result
                tokens+=size
            seconds=time.perf_counter()-start
            for method in ('BCAPD','Majority','Static'):
                output.append(dict(model=name,extracted=good,actual_tokens=tokens,seconds=seconds,**trial(c,method,w,label)))
        print(name,flush=True)
        with open('results/backbones.csv','w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=output[0])
            writer.writeheader()
            writer.writerows(output)


