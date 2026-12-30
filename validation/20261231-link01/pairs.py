# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Switch physical coupling OR corrupt the reports. Blind the decision to the switch."""
import sys,json,lzma,hashlib
from pathlib import Path
from dataclasses import replace
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'20261230-source01')]
import day
from restore import CAT,BOOK,genesis,digest,advance,canonical
from retention import slide
from source_branch import prepare,inspect,rumours,after
from source_check import from_hand,from_sight,DT,Packet,Observation,STRIP,section_check
from corroborate import visit,combine


def case(state,o,run,previous,gain):
    a=o['study']['A']
    return dict(window=o['window'],gain=gain,world=state,start=previous['seen']['A'][-1],
                goal=a['goal'],run=run,measurement=a['evidence'])


def arm(x,shift,controls=False):
    c=prepare(x)
    s,eye=inspect(x)
    t=c.window+1
    v=from_sight(c,eye)
    m=from_hand(c,x['measurement'])
    def drift(p):
        if p is None:return None
        return replace(p,sample=replace(p.sample,values=(p.sample.values[0]+shift,)))
    m,v=drift(m),drift(v)
    index=v.sample.values[0]//5
    clock=(t+1)*DT
    code=Packet(BOOK,c.version,Observation(c.subject(),replace(STRIP,name='segment-5'),
        1,clock,clock,(index,),arrival_kind='simulated',error_abs=(0,)))
    a=section_check(c,rumours(c.start_mm),m,v,code,view_granted=True,clock=clock,strip_access=True,pitch=5)
    obj=s['books'][BOOK]
    def read(bias=0):
        return dict(mm=obj['position_mm']+bias,revision=obj['revision'],unit='mm')
    phase=x['world']['bodies']['B']['rest_status']
    w=visit(c.run,t,c.book,phase,read)
    kind,offer=combine(c,a,w,t,valid=True)
    if controls:
        for mode in ('decline','unshared','withdraw','leave','no_slot','blocked'):
            def leak():raise AssertionError(mode)
            assert visit(c.run,t,c.book,phase,leak,mode) is None
        assert visit(c.run,t,c.book,phase,read,'late_revoke') is None
        if w:
            for bad in (dict(w,at=t-1),dict(w,book='red2'),dict(w,from_seat='A'),
                        dict(w,run='bad'),dict(w,path='shelf-read'),
                        dict(w,reading=dict(w['reading'],revision=c.version-1))):
                assert combine(c,a,bad,t,valid=True)[1] is None
            assert combine(c,a,w,t,valid=False)[1] is None
    common=visit(c.run,t,c.book,phase,lambda:read(shift))
    all_fail=combine(c,a,common,t,valid=True)[0]=='consistent' and shift!=0
    result=after(x,s,offer)
    position=result['position_mm']
    return dict(projection=digest(a),reading=a['position_mm'],blind_offer=a['offer_mm'],status=kind,
                offered=offer,executed=result['executed'],wrong_if_all_biased=all_fail,phase=phase,
                absolute_mm=abs(position-c.start_mm-c.goal_mm),post=obj['position_mm'])


def run(root):
    prior=json.loads((here.parent/'20261230-daily04/results.json').read_bytes())
    data=lzma.decompress(b''.join(f.read_bytes() for f in sorted(root.glob('series.xz.*'))))
    assert hashlib.sha256(data).hexdigest()==prior['sha256']
    history=genesis(CAT)
    rows=[]
    for raw in data.splitlines():
        event,h=json.loads(raw)
        run_id=event['run']
        frame=event['input']
        old=history
        history,o=advance(old,frame,run_id)
        assert digest(history)==event['state_digest'] and o==event['output']
        if BOOK not in o.get('object_deltas',{}):continue
        x=case(history,o,run_id,old,frame['gain'])
        base=arm(x,0,True)
        r=dict(at=x['window'],prior=h,clean=base,pairs=[])
        rows.append(r)
        if not x['measurement']:continue
        for delta in (-6,6):
            alt=x['measurement']['sensed']+delta
            u=x['measurement']['drive']
            candidates=[p for p in range(500,1001) if slide(u,p)==alt]
            if not candidates:continue
            varied=candidates[len(candidates)//2]
            state,v=advance(old,dict(frame,gain=varied),run_id)
            y=case(state,v,run_id,old,varied)
            assert y['measurement']['sensed']==alt and y['measurement']['drive']==u
            slipped=arm(y,0)
            drifted=arm(x,delta)
            assert slipped['projection']==drifted['projection']
            assert slipped['post']==drifted['post']+delta
            assert drifted['status'] in ('conflict','no_authorized_check') and not drifted['executed']
            r['pairs'].append(dict(delta=delta,alternate=varied,slip=slipped,drift=drifted))
    assert len(rows)==82 and digest(history)==prior['anchor']['state']
    pairs=[p for r in rows for p in r['pairs']]
    clean=[r['clean'] for r in rows]
    summary=dict(identical_inputs=len(pairs),unique_windows=sum(bool(r['pairs']) for r in rows),
      no_reachable_pair=sum(not r['pairs'] for r in rows if r['clean']['reading'] is not None),
      clean_status=Counter(a['status'] for a in clean),clean_moves=sum(a['executed'] for a in clean),
      clean_inside=sum(a['absolute_mm']<=4 for a in clean),
      drift=Counter(p['drift']['status'] for p in pairs),slip=Counter(p['slip']['status'] for p in pairs),
      slip_followups=sum(p['slip']['executed'] for p in pairs),
      admitted_if_all_wrong=sum(p['drift']['wrong_if_all_biased'] for p in pairs))
    assert summary['drift']['conflict']==summary['slip']['consistent']>0
    return rows,summary


if __name__=='__main__':
    rows,summary=run(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(canonical(rows))
    print(canonical(summary))
