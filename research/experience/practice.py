# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Isolated offline pressure balancing. No plant state or evaluation labels in fitting."""
import math
from statistics import fmean
from dataclasses import dataclass

MODES=('history','shuffled','none','fixed')
SITES=('index','middle')

def positive(x):
    return type(x) in (float,int) and math.isfinite(x) and x>0

def fit(rows,shuffle=False):
    if len(rows)!=5 or len(set(r['trial'] for r in rows))!=5:
        raise ValueError('training identities')
    curves=[]
    for k in SITES:
        pairs=[]
        for row in rows:
            if row['valid'] is not True or not all(positive(row[k][v]) for v in ('mm','uN')):
                raise ValueError('inadmissible history')
            pairs.append((row[k]['mm'],row[k]['uN']))
        pairs.sort()
        x,y=zip(*pairs)
        if len(set(x))!=len(x):raise ValueError('repeated setting')
        curves.append(list(zip(x,y[::-1] if shuffle else y)))
    return curves

def predict(curve,x):
    if not curve:return 500*x
    for (a,b),(c,d) in zip(curve,curve[1:]):
        if a<=x<=c:return b+(x-a)*(d-b)/(c-a)
    raise ValueError('extrapolation')

def plan(total,mode,rows=()):
    if mode not in MODES or not positive(total):raise ValueError('schedule')
    curves=fit(rows,mode=='shuffled') if mode in MODES[:2] else [None,None]
    def estimate(n):
        x=total*n/1000
        return [predict(c,d) for c,d in zip(curves,[x,total-x])]
    if mode in MODES[:2]:
        candidates=[]
        for n in range(350,751):
            try:a,b=estimate(n)
            except ValueError:continue
            candidates.append((abs(a-b),abs(n-500),n))
        if not candidates:raise ValueError('outside support')
        n=min(candidates)[-1]
    else:n=600 if mode=='fixed' else 500
    return dict(total_mm=total,mode=mode,per_mille=n,forecast_uN=estimate(n))

@dataclass(frozen=True)
class Context:
    observer:str
    form:str
    part:str
    material:str
    task:str

class Routine:
    """Prompt only. Inputs are already qualified perceptions, never mechanics labels."""
    def __init__(self,context):
        self.scope=context
        self.seen={}
        self.streak=0
        self.retired=False

    def record(self,key,scope,measured,valid=True):
        if self.retired or scope!=self.scope:return False
        if type(key)!=str or not key:raise ValueError('identity')
        row=(tuple(measured),valid)
        if key in self.seen:
            if self.seen[key]!=row:raise ValueError('changed trial')
            return False
        ok=(valid is True and len(measured)==2 and all(map(positive,measured))
            and abs(measured[0]-measured[1])<=1.)
        self.seen[key]=row
        self.streak=self.streak+1 if ok else 0
        return True

    def suggest(self,scope,attended,healthy=True,veto=False):
        if self.retired:return 'abandoned'
        if scope!=self.scope or attended is not True:return 'no_cue'
        if healthy is not True:return 'unavailable'
        if veto is not False:return 'inhibited'
        return 'suggest_reuse' if self.streak>=3 else 'unformed'

    def abandon(self):
        self.retired=True
        self.streak=0

def score(trials):
    out={}
    for mode in MODES:
        rows=[v for v in trials if v['mode']==mode]
        if len(rows)!=3:raise ValueError('incomplete')
        out[mode]=dict(forecast_mae_uN=fmean(abs(x-y) for q in rows for x,y in zip(q['forecast_uN'],q['actual_uN'])),
            imbalance_uN=fmean(abs(q['actual_uN'][0]-q['actual_uN'][1]) for q in rows),
            mean_positive_work_nJ=fmean(q['positive_work_nJ'] for q in rows))
    passed=all(out['history'][k]<out[m][k] for k in ['forecast_mae_uN','imbalance_uN'] for m in MODES[1:])
    return dict(means=out,performance='PASS_WITH_SCOPE' if passed else 'FAIL')
