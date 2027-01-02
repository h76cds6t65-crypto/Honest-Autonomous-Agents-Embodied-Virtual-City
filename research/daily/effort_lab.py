# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Forecast *before* a proposal. None of the inputs encode the test surface."""
from fractions import Fraction
from retention import predict
from work_lab import can_cover
from room import integer
from ledger import digest


def estimate(run,previous,sample,charge,now,remaining,allowance,*,granted):
    """Allowance is an optional effort preference, not the reserve or a medical limit.
    The hard 80 mm preflight is unchanged. For this single prior sample, propagate
    measurement rounding into an interval for travel at the same coupling.
    """
    wait=dict(action='defer',proposal=None)
    if not (granted is True and integer(remaining,-45,45) and abs(remaining)>4
            and integer(allowance,0,320) and sample and charge and previous
            and can_cover(previous.get('ATP_J'),4)
            and previous.get('muscle_activation',0)>=.1
            and not (previous.get('sleep_pressure',1)>=.5 and previous.get('melatonin_drive',1)>=1)):
        return dict(wait,why='no scope or reserve')
    if not (sample['source'][:3]==[run,'A','M'] and sample['unit']=='mm' and
            sample['window']==charge['t'] and 0<now-charge['t']<=96 and
            sample['quantization_mm']==.5 and charge['work_mJ']==abs(sample['sensed']) and
            charge['delta_mJ']['ATP_J']==-4*charge['work_mJ'] and sample['drive']*sample['sensed']>0):
        return dict(wait,why='unsupported history')
    sign=1 if remaining>0 else -1
    u=abs(sample['drive'])
    y=abs(sample['sensed'])
    comparisons=[]
    for dist in range(abs(remaining),max(4,abs(remaining)-5),-1):
        drive=abs(predict([sample],now,sign*dist))
        lo,hi=[round(Fraction(drive*(2*y+e),2*u)) for e in (-1,1)]
        spend=4*hi
        comparisons.append([sign*dist,drive,lo,hi,spend])
        if max(abs(abs(remaining)-r) for r in (lo,hi))<=4 and spend<=allowance:
            return dict(action='full' if dist==abs(remaining) else 'shorter',proposal=sign*dist,
                        bound_mJ=spend,compared=comparisons,source=digest(charge))
    return dict(wait,why='no affordable candidate within original tolerance',
                compared=comparisons,source=digest(charge))



def from_trial(prior,reading,now,residual,limit,*,granted):
    """Veto or narrow an option, never treat a test coupon as self practice."""
    from retention import compatible
    if not (granted is True and reading and reading.get('source')=='test-slide' and
            reading.get('at')==now-1 and reading.get('unit')=='mm' and
            integer(reading.get('sensed'),10,20) and reading.get('drive')==20 and
            reading.get('scope')==digest([prior['source'][:3],'red1',prior['tip'],now-1])
            and integer(limit,0,320) and integer(residual,-45,45) and abs(residual)>4):
        return dict(action='defer',proposal=None,why='missing test')
    ok=compatible([prior],reading)
    use=[prior] if ok else []
    direction=1 if residual>0 else -1
    samples=[reading]+use
    lo=max(Fraction(2*r['sensed']-1,2*r['drive']) for r in samples)
    hi=min(Fraction(2*r['sensed']+1,2*r['drive']) for r in samples)
    for d in range(abs(residual),4,-1):
        u=abs(predict(use,now,d*direction))
        low,high=round(lo*u),round(hi*u)
        if abs(residual)-4<=low<=high<=abs(residual)+4 and 4*high<=limit:
            return dict(action='keep' if ok else 'quarantine',proposal=d*direction,
                        bound_mJ=4*high,history_used=ok)
    return dict(action='defer',proposal=None,why='insufficient predicted travel',history_used=ok)
