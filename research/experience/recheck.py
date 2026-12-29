# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline two-pad contrast. A prediction mismatch never clears an interlock."""
import math
from residual import gap
from practice import fit,predict

def estimate(history,stroke_um,n=609):
    if type(n)!=int or not 599<=n<=619 or stroke_um not in (67,68):
        raise ValueError('out of fixture')
    d=stroke_um/1000
    u=d*n/1000
    return [predict(c,x) for c,x in zip(fit(history),(u,d-u))]

def inspect_pair(forecast,observed,status):
    fail=dict(protect=True,over=None,stale=None,block_reuse=True,
              cue=None,residual=None,measured_gap=None)
    if status!='OK':return fail
    try:
        if not all(type(p) in (list,tuple) for p in (forecast,observed)):return fail
        observed_gap=gap(observed)
        error=observed_gap-gap(forecast)
        if not math.isfinite(error):return fail
    except (ValueError,TypeError,OverflowError):
        return fail
    over=abs(observed_gap)>1
    stale=abs(error)>.65
    return dict(protect=over,over=over,stale=stale,block_reuse=over or stale,
                cue='review' if stale and not over else None,
                residual=error,measured_gap=observed_gap)

def transfer(history,observed,*,status,task=False):
    """Create predictions for an independently authorized trial after release."""
    verdict=inspect_pair(estimate(history,68),observed,status)
    if task is not True or verdict['over'] is None:return None
    def learned(n):
        return gap(estimate(history,67,n))+verdict['residual']
    baseline=gap(estimate(history,67))
    adjustment=None
    if verdict['over']:
        n=min(range(599,620),key=lambda i:(abs(learned(i)),abs(i-609),i))
        adjustment=dict(per_mille=n,predicted_gap=learned(n))
    return dict(baseline=baseline,updated=learned(609),adjustment=adjustment)
