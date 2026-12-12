"""Collect exact sample keys, including fractions, from v14/tests/contact_motion.py."""
import hashlib
import json
from pathlib import Path
import sys

def group(folder,lo,hi,rate):
    rows=[]
    expected=set()
    for tick in range(lo*rate,hi*rate+1):
        a,b=divmod(tick,rate)
        key=f'{a:03}' if not b else f'{a:03}_{b}of{rate}'
        p=folder/(key+'.json')
        expected.add(p)
        sample=json.loads(p.read_text())
        assert set(sample)=={'A04'}
        hit,count,external=sample['A04']
        assert count>0
        rows.append(dict(frame=tick/rate,cross=hit,blocks=count,outside=external))
    assert set(folder.glob('*.json'))==expected
    return rows

if __name__=='__main__':
    model,work,output=map(Path,sys.argv[1:4])
    data=dict(input_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),integer=group(work/'motion',1,97,1))
    if '--integers-only' not in sys.argv:
        data['quarter']=group(work/'quarters',44,49,4)
        assert data['quarter'][::4]==data['integer'][43:49]
    output.write_text(json.dumps(data,indent=1)+'\n')
    for k in ['integer','quarter']:
        if k in data:
            print(k,len(data[k]),sum(r['cross'] for r in data[k]),sum(r['outside'] for r in data[k]))
