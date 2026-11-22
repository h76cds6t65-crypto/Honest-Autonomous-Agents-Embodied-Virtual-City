"""Run the closed heart/bilateral gas circuit, a digestive/renal mass ledger, and control feedback paths.
All quantities, kinetics and setpoints are test fixtures. No physiological calibration is implied.
"""
from pathlib import Path
import json, math, csv
import numpy as np
from heart import run as heart,EDGES as HEART_EDGES,NAMES
from connections import EDGES,EXTERNAL
from benches import hormone
R=Path(__file__).resolve().parents[1]
def assert_path(domain,ids):
    for a,b in zip(ids,ids[1:]):assert (domain,a,b) in EDGES,(domain,a,b)
def cardiopulmonary(heart_factor,occlude=False,seconds=18):
    assert_path('blood',['A01','B04','B05','A02','B07','A01']);assert_path('blood',['B04','B06','A03','B08','A01']);assert_path('blood',['A01','B01','B10','B03','A01'])
    q=heart(record_every=3);s=q['samples'];tbeat=60/q['rate_bpm'];dt=.0025
    v=np.array([s[0]['V_mL'][n]*heart_factor for n in NAMES]);blood=np.outer(v,[.15,.055])
    airv=np.array([4.,6.]);air=np.outer(airv,[.190,.019]);initial=air.sum(0)+blood.sum(0)
    env=np.zeros(2);use=np.zeros(2);flux=np.zeros((2,2));history=[];maxerr=0.
    for step in range(round(seconds/dt)):
        now=step*dt;phase=(now/tbeat)%1;h=s[min(len(s)-1,int(phase*len(s)))]
        v=np.array([h['V_mL'][n]*heart_factor for n in NAMES]);conc=blood/v[:,None];ac=air/airv[:,None];db=np.zeros_like(blood);da=np.zeros_like(air)
        for label,i,j,_,_ in HEART_EDGES:
            volume=h['Q_mL_s'][label]*heart_factor*dt
            if volume<0:volume=-volume;i,j=j,i
            tracer=conc[i]*volume;db[i]-=tracer;db[j]+=tracer
        breath=(1.3+.60*math.sin(2*math.pi*now/3.5))*np.array([.32 if occlude else 1.,1.3])
        for side in [0,1]:
            ventilation=breath[side]*dt*(np.array([.21,.0004])-ac[side])
            exchanged=(ac[side]-conc[4])*np.array([.34,.49])*dt*[.45,.55][side]
            da[side]+=ventilation-exchanged;db[4]+=exchanged;flux[side]+=exchanged;env+=ventilation
        metabolic_O2=min(.031*dt,.04*blood[6,0]);source=np.array([-metabolic_O2,.84*metabolic_O2])
        db[6]+=source;use+=source;blood+=db;air+=da
        err=air.sum(0)+blood.sum(0)-initial-env-use
        maxerr=max(maxerr,max(abs(err)))
        assert np.min(air)>-1e-9 and np.min(blood)>-1e-9 and maxerr<1e-8
        if step%200==0:history.append([now,float(conc[6,0]),float(ac[0,0]),float(ac[1,0])])
    return dict(duration_s=seconds,heart_rate_bpm=q['rate_bpm'],dt_s=dt,assembled_aortic_mL_beat=q['forward_mL_per_last_beat']['aortic']*heart_factor,
        O2_uptake_umol=flux[:,0].tolist(),CO2_released_umol=(-flux[:,1]).tolist(),gas_balance_max_error_umol=maxerr,
        oxygen_consumed_umol=-use[0],CO2_produced_umol=use[1],flow_and_gas_coupling='8 vascular stores + 2 alveolar compartments, perfusion from four-chamber beat',trace_t_systemicO2_leftO2_rightO2=history)
def meal_renal(block_left=False):
    assert_path('food',['INTAKE','D01','D08','D09','D10','E01','E02','E03','E04','E06','E07','E08','EXTERIOR'])
    assert_path('blood',['E02','B11','E09','B03']);assert_path('urine',['C01','C03','C05','C06','EXTERIOR']);assert_path('urine',['C02','C04','C05'])
    # mmol glucose-equivalent with conservative pair transfers; water uses a separate mL ledger.
    names=['D10','E01','E02','E03','B11','E09','blood','glycogen','E04','E06','E07','stool']
    G={s:0. for s in names};G['D10']=1.2;W={'blood':12.,'C01':0.,'C02':0.,'C03':0.,'C04':0.,'C05':0.,'out':0.}
    def move(state,a,b,x):
        n=min(max(0.,x),state[a]);state[a]-=n;state[b]+=n;return n
    arrival={};water_err=0.;glucose_err=0.;urine=[0.,0.];received=[0.,0.];processed_bile=[.40,0.,0.];pancreas=[.55,0.,0.]
    for j in range(800):
        dt=.05
        for a,b,rate in [('E07','stool',.035),('E06','E07',.08),('E04','E06',.1),('E03','E04',.04),('E02','E03',.09),('E01','E02',.2),('D10','E01',.16),('B11','E09',.35),('E09','blood',.12),('E09','glycogen',.09),('E02','B11',.16),('E03','B11',.14)]:
            n=move(G,a,b,G[a]*(1-math.exp(-rate*dt)))
            if n>1e-9 and b not in arrival:arrival[b]=j*dt
        for side,(kid,ureter,filtration) in enumerate([('C01','C03',.02),('C02','C04',.024)]):
            filt=move(W,'blood',kid,filtration*dt);back=move(W,kid,'blood',filt*.91)
            u=move(W,kid,ureter,filt-back);urine[side]+=u
            if not (block_left and side==0):received[side]+=move(W,ureter,'C05',W[ureter]*.35*dt)
        if j>420:move(W,'C05','out',W['C05']*.18*dt)
        # Two explicitly separate routes of digestive secretions: E10/E12 and E11/E13.
        for pool,rate in [(processed_bile,.29),(pancreas,.24)]:
            x=pool[0]*(1-math.exp(-rate*dt));y=pool[1]*(1-math.exp(-.36*dt));pool[0]-=x;pool[1]+=x-y;pool[2]+=y
        water_err=max(water_err,abs(sum(W.values())-12));glucose_err=max(glucose_err,abs(sum(G.values())-1.2))
    assert arrival['B11'] < arrival['E09'] < arrival['blood'] and min(G['glycogen'],W['out'])>0
    assert water_err<1e-9 and glucose_err<1e-9 and abs(sum(processed_bile)-.4)<1e-9 and abs(sum(pancreas)-.55)<1e-9
    return dict(duration_s=40,glucose_equivalent_mmol=G,water_mL=W,bile_tracer_source_duct_gut_mmol=processed_bile,pancreatic_tracer_source_duct_gut_mmol=pancreas,first_arrival_s=arrival,
                glucose_residual_mmol=glucose_err,water_residual_mL=water_err,urine_produced_mL=urine,ureter_delivery_mL=received,left_occluded=block_left)
def feedback():
    assert_path('nerve',['G08','F02','F01','F03','A01']);assert_path('hormone',['F01','F04','F11','F01'])
    stim=np.zeros(180);stim[20:80]=1.;p=hormone(stim,1.5,4,n=len(stim));ad=hormone(p,2.1,8,n=len(p),feedback=.55);rate=90+6*p-2*ad;motility=1-.1*p;assert max(rate)>90 and min(motility)<1 and np.argmax(ad>0)>np.argmax(p>0)
    heat=2.43e3*.035;water=.08;evap=.035;remain=water-evap
    return dict(input_pulse_s=[2,8],stimulation_peak_HR_bpm=max(rate),min_motility_ratio=min(motility),adrenal_latency_s=.1*(np.argmax(ad>0)-20),secreted_water_g=water,vapor_g=evap,surface_water_g=remain,evaporative_J=heat)
def run(out=R/'qa/integrated_trials.json'):
    reg=json.loads((R/'src/specification.json').read_text())['items'];known={x['id'] for x in reg}
    graph={p:set() for p in known}
    for domain,a,b in EDGES:
        assert a in known|set(EXTERNAL) and b in known|set(EXTERNAL)
        if a in known and b in known:graph[a].add(b);graph[b].add(a)
    assert len(known)==96 and all(graph[k] or k=='J06' for k in graph)
    # The optional mana subcircuit has only world supply/output ports; it is accounted separately.
    seen={'A01'};todo=list(seen)
    while todo:
        i=todo.pop()
        for other in graph[i]-seen:seen.add(other);todo.append(other)
    assert seen==known-{'J06'},known-seen
    meta=json.loads((R/'qa/unit_trials.json').read_text())['A01']['single']['metrics']
    placements=json.loads((R/'src/placements.json').read_text())
    fac=meta['geometry_volume_scale']*abs(np.linalg.det(np.array(placements['A01']['rest'])[:3,:3]))
    a=cardiopulmonary(fac);b=cardiopulmonary(fac,True);assert b['O2_uptake_umol'][0]<a['O2_uptake_umol'][0]
    u,v=meal_renal(),meal_renal(True);assert v['ureter_delivery_mL'][0]==0 and v['water_mL']['C03']>u['water_mL']['C03'] and abs(v['ureter_delivery_mL'][1]-u['ureter_delivery_mL'][1])<1e-12
    z=dict(components=len(known),directed_edges=len(EDGES),physical_and_signal_connected_component=len(seen),mana_separate_world_boundary=True,cardiopulmonary_baseline=a,cardiopulmonary_left_restriction=b,meal_renal_baseline=u,meal_renal_left_obstruction=v,neural_endocrine_thermal=feedback())
    out.write_text(json.dumps(z,ensure_ascii=False,indent=2,default=lambda x:x.item()));return z
if __name__=='__main__':run()
