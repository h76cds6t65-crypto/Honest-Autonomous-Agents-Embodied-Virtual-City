# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Reproduce each eligible checkpoint before forking. The examiner alone sees the world log."""
import json,lzma,hashlib,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'20261230-daily04')]+[str(here.parents[1]/'research'/d)
                                                 for d in ('daily','experience','senses')]
from long_run import CAT,BRANCH,BOOK,Cycle,canonical,digest,advance
from room import require
from shelf import genesis
from retention import predict

if not __debug__:
    raise RuntimeError('assertions required')


def extract(folder):
    root=Path(folder)
    baseline=json.loads((here.parent/'20261230-daily04/results.json').read_bytes())
    pin=baseline['anchor']
    raw=lzma.decompress(b''.join(n.read_bytes() for n in sorted(root.glob('series.xz.*'))))
    require(hashlib.sha256(raw).hexdigest()==baseline['sha256'],'archive')
    with Cycle(':memory:',BRANCH,CAT) as db:
        require(db.run==pin['run'],'different branch or catalog')
    state=genesis(CAT)
    head='ROOT'
    records=[]
    for i,line in enumerate(raw.splitlines()):
        r,h=json.loads(line)
        require(r['step']==i and r['run']==pin['run'] and r['parent']==head and
                digest([head,r])==h and r['command']['action']=='NO_ACTION','history')
        prior=state
        state,o=advance(prior,r['input'],pin['run'])
        require(o==r['output'] and r['state_digest']==digest(state),'semantic replay')
        head=h
        if BOOK not in o.get('object_deltas',{}):
            continue
        delta=o['object_deltas'][BOOK]
        before=prior['books'][BOOK]
        after=state['books'][BOOK]
        s=o['study']['A']
        eye=prior['seen']['A'][-1]
        require(delta['prior']==prior['tips'][BOOK] and delta['tip']==state['tips'][BOOK]
                and delta['tip']==digest({k:v for k,v in delta.items() if k!='tip'}) and
                delta['operation']=='move' and delta['actor']=='A' and delta['book']==after,'book chain')
        require(eye['object_id']==BOOK and eye['origin']=='world_observation' and
                eye['at']==s['sighting'] and eye['revision']==s['revision']==before['revision'] and
                eye['position_mm']==before['position_mm'] and after['revision']==before['revision']+1,
                'initial observation')
        if s['evidence'] is not None:
            require(s['evidence']['tip']==delta['tip'] and
                    s['evidence']['sensed']==after['position_mm']-before['position_mm'],'feedback mismatch')
        history=prior['notebooks']['A']['samples']
        require(all(t['window']<o['window'] for t in history) and
                s['drive']==predict(history,o['window'],s['goal']),'pre-move estimate')
        records.append(dict(event=h,window=o['window'],run=pin['run'],start=eye,goal=s['goal'],
                            history=history,measurement=s['evidence'],gain=r['input']['gain'],world=state))
    require(i+1==pin['records'] and head==pin['tail'] and digest(state)==pin['state']
            and state['tips']==pin['object_tips'] and len(records)==82,'truncated')
    return records


if __name__=='__main__':
    trials=extract(sys.argv[1])
    with lzma.open(sys.argv[2],'xt') as f:
        for row in trials:
            f.write(canonical(row)+'\n')
    print('Verified 82 state branches')
