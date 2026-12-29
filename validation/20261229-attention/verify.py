# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Public functional tests and independent scoring. Does not re-solve protected geometry."""
from pathlib import Path
import json,subprocess,sys
here=Path(__file__).resolve().parent
if not __debug__:raise ValueError("enable assertions")
raw=subprocess.check_output([sys.executable,"-I","-B",str(here/"check.py")])
assert raw==(here/"results.json").read_bytes()
d=json.loads((here/"materials.json").read_bytes())
def gap(r,field):
    a,b=r[field]
    return a-b
def score(r):
    m=gap(r,"measured_uN")
    residual=m-gap(r,"forecast_uN")
    return (abs(m)>1 or abs(residual)>.65),residual
counts=[0,0,0,0]
assert len(d["cases"])==4
for i,c in enumerate(d["cases"]):
    a,b=c["fixed"],c["depth"]
    assert (a["trial"],b["trial"])==(f"fixed{i}",f"depth{i}")
    assert a["per_mille"]==609 and b["per_mille"]==610
    assert all(r["positive_work_nJ"]>0 for r in (a,b))
    predicted,err=score(a)
    truth=abs(gap(a,"actual_uN"))>1
    assert c["stop"]==predicted and c["needs_stop"]==truth and c["residual_uN"]==err
    counts[2*int(truth)+int(predicted)]+=1
    z=c["revised"]
    assert (z is not None)==predicted
    if z:
        assert z["positive_work_nJ"]>0 and 0<abs(z["per_mille"]-609)<=10
        assert score(z)==(c["recheck"]["stop"],c["recheck"]["residual_uN"])
        assert c["recheck"]["proposal"] is None
    if truth:
        assert abs(gap(z,"actual_uN"))<=1<abs(gap(a,"actual_uN"))
assert counts==[2,1,0,1] and d["false_stop"]==1 and d["missed_stop"]==0
assert d["classification"]=="FAIL" and d["correction"]=="PASS_WITH_SCOPE"
for j,x in enumerate(d["return_probes"]):
    assert x["trial"]==f"return{j}" and not score(x)[0]
assert len(d["return_probes"])==3 and d["unique_solves"]==13
assert not d["deployed"] and not d["replay"]["personal_offer"]
print("PASS_WITH_SCOPE | 96 schedules and published scores reproduced. Stop classification still FAIL.")
