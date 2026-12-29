# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Force readout only, at one declared stroke. No material, load-cell or future data."""
from practice import fit, predict, positive

def gap(pair):
    if len(pair)!=2 or not all(positive(x) for x in pair):raise ValueError("invalid force")
    return pair[0]-pair[1]

def schedule(history,n):
    if type(n)!=int or abs(n-609)>10:raise ValueError("step limit")
    x=.068*n/1000
    return dict(total_mm=.068,per_mille=n,forecast_uN=[
        predict(c,d) for c,d in zip(fit(history),(x,.068-x))])

def evaluate(history,n,forces,*,status,authorized=False):
    if status!="OK" or forces is None:
        return dict(stop=True,reason="sensor",proposal=None)
    try:observed=gap(forces)
    except (ValueError,TypeError):return dict(stop=True,reason="invalid",proposal=None)
    predicted=lambda m:gap(schedule(history,m)["forecast_uN"])
    residual=observed-predicted(n)
    stop=abs(observed)>1 or abs(residual)>.65
    proposal=None
    if stop and n==609 and authorized is True:
        slope=(predicted(610)-predicted(608))/2
        if slope>0:
            target=609+max(-10,min(10,round(-observed/slope)))
            if target!=609:proposal=schedule(history,target)
    return dict(stop=stop,reason="gap" if abs(observed)>1 else "residual" if stop else "ok",
                measured_gap_uN=observed,residual_uN=residual,proposal=proposal)
