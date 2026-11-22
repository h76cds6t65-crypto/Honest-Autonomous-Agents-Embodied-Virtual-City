"""Four compliant chambers and eight volume stores. Units mL, kPa, s.
Synthetic workbench parameters. These are not fitted to the Q character.
"""
from math import pi, sin, isfinite

CHAMBERS = ('RA', 'RV', 'LA', 'LV')
NAMES = CHAMBERS + ('PA', 'PV', 'SA', 'SV')
EDGES = (('tricuspid',0,1,.0025,True),('pulmonary',1,4,.003,True),
         ('pulmonary_bed',4,5,.078,False),('pulmonary_veins',5,2,.008,False),
         ('mitral',2,3,.0023,True),('aortic',3,6,.003,True),
         ('systemic_bed',6,7,.54,False),('caval_return',7,0,.012,False))
VALVES=('tricuspid','pulmonary','mitral','aortic')
def pulse(phase,start,width):
    t=(phase-start)%1
    return sin(pi*t/width)**2 if t<width else 0.
def pressures(v,phase):
    a=pulse(phase,.77,.23)
    b=pulse(phase,.035,.42)
    return [(v[0]-1.4)*(.12+.34*a),(v[1]-1.3)*(.060+.54*b),
            (v[2]-1.4)*(.16+.38*a),(v[3]-1.3)*(.090+2.15*b),
            (v[4]-2)/2.1,(v[5]-5)/5.5,(v[6]-5)/1.35,(v[7]-12)/15]
def run(rate=90,dt=.0004,beats=32,record_every=8):
    tbeat=60/rate
    # Explicit seed volumes in mL, with compliance encoded in pressures().
    v=[5.,10.,6.,11.,7.,15.,19.,22.]
    res=0.; integral={k:0. for k in VALVES}; negative={k:0. for k in VALVES}
    samples=[];lastp={}; max_residual=0.
    pre=[v.copy()]
    nper=round(tbeat/dt);h=tbeat/nper
    for step in range(nper*beats):
        ph=(step%nper)/nper
        p=pressures(v,ph)
        net=[0.]*len(v); flows={}; dp={}
        for label,i,j,r,valve in EDGES:
            delta=p[i]-p[j];q=(max(0.,delta) if valve else delta)/r
            flows[label]=q;dp[label]=delta;net[i]-=q;net[j]+=q
            if step>=nper*(beats-1) and valve:
                integral[label]+=max(0.,q)*h;negative[label]+=max(0.,-q)*h
        if step>=nper*(beats-1) and step%record_every==0:
            samples.append(dict(phase=ph,t_s=ph*tbeat,V_mL=dict(zip(NAMES,v)),P_kPa=dict(zip(NAMES,p)),Q_mL_s=flows,deltaP_kPa=dp))
        old=v[:];v=[x+qi*h for x,qi in zip(v,net)]
        max_residual=max(max_residual,max(abs(new-o-qi*h) for new,o,qi in zip(v,old,net)))
        res=max(res,abs(sum(v)-sum(pre[0])))
        if min(v)<=0 or not all(map(isfinite,v)):raise ArithmeticError('invalid storage')
        if (step+1)%nper==0:pre.append(v[:])
    ranges={n:[min(s['V_mL'][n] for s in samples),max(s['V_mL'][n] for s in samples)] for n in CHAMBERS}
    events={k:{'open':sum(s['Q_mL_s'][k]>0 for s in samples),'closed':sum(s['Q_mL_s'][k]==0 for s in samples)} for k in VALVES}
    assert all(x['open'] and x['closed'] for x in events.values()) and min(integral.values())>0
    return dict(rate_bpm=rate,dt_s=h,beats=beats,max_global_volume_residual_mL=res,max_local_volume_residual_mL=max_residual,
                cycle_drift_mL=max(abs(a-b) for a,b in zip(pre[-1],pre[-2])),forward_mL_per_last_beat=integral,reverse_mL_per_last_beat=negative,
                chamber_range_mL=ranges,valve_observations=events,mean_aortic_L_s=rate*integral['aortic']/60000,samples=samples)
if __name__=='__main__':
    import json
    r=run();print(json.dumps({k:v for k,v in r.items() if k!='samples'},indent=2))
