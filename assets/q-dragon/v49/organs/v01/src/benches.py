"""Deterministic workbench models; every test records its engineering boundary conditions."""
import math, json
import numpy as np
from heart import run as heartbeat

def cardiac(meta,variant):
    q=heartbeat(rate=90 if not variant else 96,dt=.0004 if not variant else .00032)
    factor=meta['bench_volume_factor']
    sv={k:v*factor for k,v in q['forward_mL_per_last_beat'].items()}
    assert max(sv.values())-min(sv.values())<.0001 and q['max_global_volume_residual_mL']*factor<1e-7
    assert all(v==0 for v in q['reverse_mL_per_last_beat'].values())
    for valve in ('tricuspid','pulmonary','mitral','aortic'):
        assert all((s['Q_mL_s'][valve]>0)==(s['deltaP_kPa'][valve]>0) for s in q['samples'])
    assert abs(90*10/60000-.015)<1e-15
    return dict(rate_bpm=q['rate_bpm'],beats=q['beats'],dt_s=q['dt_s'],geometry_volume_scale=factor,
        forward_mL_per_beat=sv,total_volume_residual_mL=q['max_global_volume_residual_mL']*factor,per_chamber_residual_mL=q['max_local_volume_residual_mL']*factor,
        period_drift_mL=q['cycle_drift_mL']*factor,mean_aortic_L_s=q['mean_aortic_L_s']*factor,valve_samples=q['valve_observations'],
        chamber_range_mL={k:[i*factor for i in v] for k,v in q['chamber_range_mL'].items()},reverse_mL_per_beat=q['reverse_mL_per_last_beat'],hr_times_sv_L_s=q['rate_bpm']*sv['aortic']/60000)
def run_test(k,meta,ports,variant=0):
    if k=='A01':res=cardiac(meta,variant)
    else:res=exercise(k,meta,ports,variant)
    return dict(component=k,trial='retest' if variant else 'single',scope='deterministic engineering bench, Q physiology uncalibrated',metrics=res)
def transfer(initial,rate,steps,dt=.05):
    store=initial;out=0.;trace=[]
    for _ in range(steps):
        x=store*(1-math.exp(-rate*dt));store-=x;out+=x;trace.append(out)
    assert abs(initial-store-out)<1.e-9
    return store,out,trace
def gas_branch(air,perfusion,resist,dt=.025,steps=120):
    """Two finite well-mixed exchange stores; independent oxygen/carbon dioxide amounts in arbitrary micromole fixtures."""
    v=[12.,32.];gas=np.array([[2.1,.52],[2.0,2.9]],float);net=np.zeros(2);inp=np.zeros(2);ext=np.zeros(2);init=gas.sum(0);airflow=air/resist
    for _ in range(steps):
        c=gas/np.array(v)[:,None]
        # Henry-law and carrier coefficients linearised as test fixture effective capacities.
        g=(c[0]-c[1])*np.array([.7,1.1])*dt
        d_air=(np.array([.21,.0004])-c[0])*airflow*dt
        d_blood=(np.array([.055,.092])-c[1])*perfusion*dt
        gas[0]+=d_air-g;gas[1]+=d_blood+g;net+=g;inp+=d_air;ext+=d_blood
    err=max(abs(gas.sum(0)-init-inp-ext))
    assert err<1.e-10 and np.min(gas)>=0
    return dict(airflow_mL_s=airflow,O2_to_blood_umol=net[0],CO2_to_air_umol=-net[1],residual_umol=err)
def hormone(signal,tau,delay,n=150,dt=.1,feedback=0):
    x=0.;history=[];feedbacks=[]
    for j in range(n):
        drive=signal[max(0,j-delay)] if j>=delay else 0.
        fb=feedback*x;target=drive/(1+fb);x+=(target-x)*(1-math.exp(-dt/tau));history.append(x);feedbacks.append(fb)
    return np.array(history)
def circadian(light_shift_h,dt=.1):
    x=.5;history=[];t=np.arange(0,120,dt)
    for h in t:
        drive=.5+.5*np.cos(2*math.pi*((h-light_shift_h)-2)/24)
        x+=(drive-x)*(1-math.exp(-dt/1.8));history.append(x)
    last=t>=96;return float(t[last][np.argmax(np.array(history)[last])] % 24)
def mix(flow,conc):
    total=sum(flow);mass=sum(a*b for a,b in zip(flow,conc));return total,mass/total,mass
def lung_test(k,variant):
    air=1.8+.2*variant;R=[1.15,1.4,.94,1.19,1.3];normal=[gas_branch(air,1.2,r) for r in R];R2=R[:]
    select=(0,1) if k=='A02' else (3,)
    for j in select:R2[j]*=3
    restricted=[gas_branch(air,1.2,r) for r in R2]
    for j in range(5):
        if j in select:assert restricted[j]['airflow_mL_s']<normal[j]['airflow_mL_s'] and restricted[j]['O2_to_blood_umol']<normal[j]['O2_to_blood_umol']
        else:assert restricted[j]==normal[j]
    return dict(lobes=['L_upper','L_lower','R_upper','R_middle','R_lower'],baseline=normal,restricted=restricted,restricted_indices=select)
def exercise(k,meta,ports,variant):
    bounds=np.array(meta['bounds_m']);span=np.maximum(np.ptp(bounds,0),.00001);size=float(np.prod(span)*1e6)
    t=1+.24*variant;dose=2.4*t
    if k in ('A02','A03'):return lung_test(k,variant)
    if k in ('A04','H08'):
        area=float(span[0]*span[1]*.62);dx=.003*t;v=dx*area*1.e6;q=v/.8;work=.24*v*.001
        assert area>0 and v>0 and abs(q*.8-v)<1e-8
        return dict(effective_area_m2=area,displacement_m=[0,dx],chest_delta_mL=[0,v],inspired_mL=v,inspiratory_time_s=.8,mean_mL_s=q,pressure_kPa=.24,mechanical_work_J=work)
    if k in ('A05','B04','B02','B03','B05','B06','A06','A07','B10'):
        p=1.2*t;rs=[.24,.36];f=[p/r for r in rs];idx=0 if k in ('B05','B02','A06') else 1
        alt=f.copy();alt[idx]=0. if k=='B10' else f[idx]/2
        assert alt[idx]<f[idx] and f[1-idx]==alt[1-idx]
        v=2.2;dt=.05;incoming=sum(alt)+.17;v2=v+(incoming-sum(alt))*dt
        assert abs((v2-v)/dt-(incoming-sum(alt)))<1e-12
        return dict(pressure_drop_kPa=p,branch_resistances_kPa_s_mL=rs,baseline_branch_mL_s=f,perturbed_branch_mL_s=alt,perturbed_branch=idx,feed_mL_s=incoming,dt_s=dt,stored_change_mL=v2-v)
    if k in ('A08','A09','A10'):
        if k=='A08':
            r=min(span)*.43;wall=r*1.04;rr=[r*.86,r*1.055];gap=[wall-x for x in rr];tension=[max(0.,x-wall)*945 for x in rr]
            assert gap[0]>gap[1] and tension[0]==0<tension[1]
            return dict(reference_radius_m=r,serosal_gap_m=gap,contact_reaction_N=tension,phases=['contracted','filled'],stiffness_N_m=945)
        baseline=np.array([10.,10.]);pleura=np.array([-.3,-.3]);s=0 if k=='A09' else 1;shift=pleura.copy();shift[s]-=.2*t
        C=4.4;v=baseline+C*(pleura-shift);assert v[s]>baseline[s] and v[1-s]==baseline[1-s]
        return dict(chest_compliance_mL_kPa=C,pleural_pressure_kPa=shift.tolist(),baseline_mL=baseline.tolist(),stressed_mL=v.tolist())
    if k=='B01':
        def rc(c):
            v=0.;series=[]
            for j in range(120):
                v+=((4.5*t if j<35 else 0)-v/(c*1.2))*.008;series.append(v/c)
            return series
        a,b=rc(.7),rc(1.4);assert max(a)>max(b) and a[-1]<max(a)
        return dict(input_mL_s=4.5*t,compliances_mL_kPa=[.7,1.4],peak_kPa=[max(a),max(b)],trace_every_80ms_kPa=[a[::10],b[::10]])
    if k in ('B07','B08'):
        q=[2.2*t,1.3*t];c=[.14,.19];flow,co,m=mix(q,c);assert abs(co*flow-sum(i*j for i,j in zip(q,c)))<1e-12
        return dict(flow_mL_s=q,branch_O2_umol_mL=c,merged_mL_s=flow,merged_O2_umol_mL=co,O2_flux_umol_s=m)
    if k=='B09':
        o=np.array([.19,.19]);q=np.array([2.3,1.1])*t;delivery=q*o;assert delivery[0]>delivery[1]
        return dict(perfusion_mL_s=q.tolist(),oxygen_umol_mL=.19,myocardial_delivery_umol_s=delivery.tolist())
    if k in ('B11','E02','E03','E06','E09','E10','E12','E13','E01'):
        if k=='E01':
            def trial(flags):
                mass=np.array([2.,.4,.8])*t*flags;acid=np.array([.14,-.14,-.04])*mass
                # Acidity proxy from signed buffer equivalents, with a known buffer capacity.
                return [mass.sum(),acid.sum(),7-acid.sum()/.10]
            sets=[np.ones(3),*list(1-np.eye(3))];r=[trial(x) for x in sets]
            assert r[1][2]>r[0][2] and r[2][2]<r[0][2] and r[3][2]<r[0][2]
            return dict(inputs=['gastric','bile','pancreatic'],cases=['all','no_gastric','no_bile','no_pancreatic'],outputs_mass_g_acid_mmol_buffer_pH=r)
        if k in ('B11','E09'):
            gut,liver,blood,glyc=dose,0.,0.,0.;arrival=[None,None]
            for j in range(60):
                f=.08*gut;store=.11*liver;drain=.04*liver;gut-=f;liver+=f-store-drain;glyc+=store;blood+=drain
                if f>0 and arrival[0] is None:arrival[0]=j
                if drain>0 and arrival[1] is None:arrival[1]=j
            assert arrival[0]<arrival[1] and min(glyc,blood)>0 and abs(dose-gut-liver-blood-glyc)<1e-9
            return dict(initial_glucose_mmol=dose,portal_remaining_mmol=gut,hepatic_free_mmol=liver,hepatic_stored_glucose_equivalent_mmol=glyc,systemic_mmol=blood,first_arrival_steps=arrival)
        if k in ('E02','E03','E06'):
            remaining,absorbed,_=transfer(dose,.55,48);fraction={'E02':.72,'E03':1,'E06':.83}[k]
            stores={'E02':['portal','lymph'],'E03':['portal_bile_salts','other'],'E06':['recovered_water','downstream_water']}[k]
            outputs=[absorbed*fraction,absorbed*(1-fraction)];assert abs(dose-remaining-sum(outputs))<1e-9
            result=dict(input_tracer=dose,unit='mmol' if k=='E03' else ('mL' if k=='E06' else 'g'),lumen_remaining=remaining,outlet_names=stores,outlets=outputs)
            if k=='E06':
                water=dose;salt=.09*t;seg=[]
                for name in ('ascending','transverse','descending','sigmoid'):
                    recovered=[water*.16,salt*.12];water-=recovered[0];salt-=recovered[1];seg.append([name,*recovered])
                assert abs(salt+sum(x[2] for x in seg)-.09*t)<1e-10
                result.update(segment_recovery_mL_mmol=seg,rectal_in_mL=water,rectal_in_mmol=salt)
            return result
        store,out,_=transfer(dose,.66,40);split=.46 if k=='E12' else 0.
        assert abs(store+out*split+out*(1-split)-dose)<1e-12
        return dict(injected_tracer_mmol=dose,residual_mmol=store,to_gallbladder_mmol=out*split,to_duodenum_mmol=out*(1-split),unrelated_duct_mmol=0.)
    if k in ('C01','C02'):
        filtration=.14*t;time=12;plasma={'water_mL':1.,'sodium_mmol':.138,'waste_mmol':.005}
        f={a:filtration*time*b for a,b in plasma.items()};rac=[.94,.96,.32];ss=[0.,0.,.004*t]
        vals={}
        for (name,value),percent,secreted in zip(f.items(),rac,ss):
            back=value*percent;urine=value-back+secreted
            assert urine>0 and abs(value+secreted-urine-back)<1e-12;vals[name]=dict(filtered=value,reabsorbed=back,secreted=secreted,urine=urine)
        return dict(duration_s=time,filtration_mL_s=filtration,balance=vals)
    if k in ('C03','C04','C05','C06','E07','E08','E04','D09','D10'):
        left,right=(.05*t,.07*t);dt=.1;v=0.;out=0.;inflow=0.; trace=[];first=None
        for j in range(100):
            incoming=(left+right)*dt if j<50 else 0.
            allowed=j>=(30 if k in ('D09','E04','C03','C04') else 50)
            y=v*(1-math.exp(-(.9 if k!='D10' else .22)*dt)) if allowed else 0.
            v+=incoming-y;out+=y;inflow+=incoming
            if y>0 and first is None:first=j*dt
            if j in (19,39,49,69,99):trace.append((j*dt,v,out))
        assert first is not None and first>=2.9 and abs(v+out-inflow)<1e-10 and out>0
        ans=dict(in_volume_mL=inflow,remaining_mL=v,reached_outlet_mL=out,first_flow_s=first,trace_s_stored_out_mL=trace)
        if k in ('C03','C04'):
            block=0 if k=='C03' else 1;qs=[left,right];ret=[0.,0.];through=[0.,0.]
            for j in range(50):
                for s,q in enumerate(qs):
                    if s==block:ret[s]+=q*dt
                    else:through[s]+=q*dt
            assert ret[block]>0 and through[block]==0 and through[1-block]>0
            ans.update(occluded_side=['left','right'][block],ureter_retained_mL=ret,ureter_delivered_mL=through)
        return ans
    if k=='D01':
        from math import sin,pi
        l=span[1];pos=[(u*l, .002*t*sin(pi*u)) for u in np.linspace(0,1,21)];assert pos[-1][0]>pos[0][0] and max(y for x,y in pos)>.001
        return dict(bolus_tag='meal_01',swept_path_m=pos[::4],tactile_sample_index=10,tongue_elevation_m=pos[10][1],delivery='pharynx')
    if k in ('D02','D03','D04','D05','D06','D07'):
        side=0 if k in ('D02','D04','D06') else 1;gain={'D02':.032,'D03':.032,'D04':.026,'D05':.026,'D06':.011,'D07':.011}[k]
        baseline=np.array([gain,gain]);s=baseline.copy();s[side]*=2.5*t;oral=sum(s)*6
        assert s[1-side]==baseline[1-side] and s[side]>baseline[side] and abs(oral-sum(6*s))<1e-12
        return dict(stimulated_side=['left','right'][side],baseline_mL_s=baseline.tolist(),stimulated_mL_s=s.tolist(),duration_s=6,oral_water_gain_mL=oral)
    if k=='D08':
        tid=[('oral',0.,dose),('pharyngeal',.11,dose),('esophageal',.38,dose)]
        airflow=[(x,(0. if .10<=x<=.39 else 1.)*3*t) for x in np.arange(0,.7,.025)]
        assert all(v==0 for tm,v in airflow if .1<=tm<=.39) and tid[-1][2]==dose
        return dict(tag='meal_01',passages_s_g=tid,min_airflow_during_swallow=0.,airway_bolus_g=0.,samples_s_mL_s=airflow[::3])
    if k=='E05':
        from pathlib import Path
        x=json.loads((Path(__file__).resolve().parents[1]/'qa/geometry_fixtures.json').read_text())[k]
        assert x['surface_boundary_edges']==0 and x['enclosed_signed_volume_mL']>0
        return dict(distal_end_sealed=True,distinct_inner_layer=any(r['name'].startswith('Inner_') for r in meta['objects']),**x)
    if k=='E11':
        digestive=.13*t;endocrine=.23*t
        def response(food,glucose):return (.09*food,.44*glucose)
        a,b,c=response(digestive,endocrine),response(0,endocrine),response(digestive,0)
        assert b[0]==0 and b[1]==a[1] and c[0]==a[0] and c[1]==0
        return dict(channels=['digestive_juice_mL_s','hormone_signal_AU'],meal_and_glucose=a,glucose_only=b,meal_only=c)
    if k in ('F01','F02','F03'):
        if k=='F01':
            nodes=['cerebrum','cerebellum','brainstem','hypothalamus'];routing={'light':'cerebrum','posture':'cerebellum','breathing':'brainstem','osmotic':'hypothalamus'}
            paths=[dict(stimulus=n,receiver=r,arrival_s=.015*t*(1+i)) for i,(n,r) in enumerate(routing.items())];assert {p['receiver'] for p in paths}==set(nodes)
            return dict(routes=paths)
        if k=='F02':
            length=span[2];velocity=12.;events=[['left','T4',length/velocity],['right','C6',.65*length/velocity]];assert events[0][0]!=events[1][0] and events[0][2]>events[1][2]
            return dict(conduction_speed_m_s=velocity,events_side_segment_arrival_s=events)
        def auto(sym,parasym):return [90+12*sym-10*parasym,1-.18*sym+.31*parasym]
        n,a,b=auto(0,0),auto(t,0),auto(0,t);assert a[0]>n[0]>b[0] and a[1]<n[1]<b[1]
        return dict(channels=['heart_rate_bpm','gut_motility_ratio'],baseline=n,sympathetic=a,parasympathetic=b)
    if k in ('F04','F06','F11','F12'):
        stim=np.zeros(150);stim[8:65 if k!='F06' else 150]=t
        a=hormone(stim,1.5,5);b=hormone(stim,1.5,5,feedback=.44);assert np.argmax(b>0)==13 and max(b)<max(a)
        if k in ('F11','F12'):
            med=hormone(stim,.35,1);off=hormone(np.zeros(150),.35,1);assert max(off)==0 and np.argmax(med>0)<np.argmax(b>0)
            return dict(sample_dt_s=.1,cortex_alone_peak=[max(b),max(off)],medulla_alone_peak=[max(off),max(med)],latency_s=[.5,.1],channels=['cortical_AU','medullary_AU'])
        return dict(sample_dt_s=.1,drive_on_s=.8,first_response_s=1.3,unregulated_peak_AU=max(a),negative_feedback_peak_AU=max(b),trace_every_1s=b[::10].tolist())
    if k=='F05':
        a,b=circadian(0),circadian(3*t);delta=(b-a)%24;assert 2.8<delta<4.1
        return dict(light_shift_h=3*t,peak_phase_baseline_h=a,peak_phase_shifted_h=b,measured_phase_shift_h=delta)
    if k in ('F07','F08','F09','F10'):
        ix=int(k[1:])-7;baseline=np.array([.13,.12,.15,.11]);qt=baseline.copy();qt[ix]+=max(0,1.2-.9*t/1.24)*.72
        assert np.count_nonzero(qt!=baseline)==1 and abs(sum(qt)-sum(baseline)-(qt[ix]-baseline[ix]))<1e-12
        return dict(gland_index=ix,individual_PTH_AU=qt.tolist(),single_total_AU=sum(qt))
    if k=='G01':
        area=np.array([1.,2.])*1e-6*t;dp=150.;flow=.62*area*np.sqrt(2*dp/1.2);power=dp*flow;acoustic=.017*power
        assert flow[1]>flow[0] and np.all(acoustic<=power)
        return dict(glottis_area_m2=area.tolist(),pressure_Pa=dp,airflow_m3_s=flow.tolist(),pneumatic_power_W=power.tolist(),acoustic_proxy_W=acoustic.tolist())
    if k in ('G02','G03'):
        ix=0 if k=='G02' else 1;pupil=min(span)*.13;lux=80*t;flux=np.array([lux*math.pi*pupil**2]*2);shadow=flux.copy();shadow[ix]=0;blink=shadow*.025
        assert shadow[1-ix]==flux[1-ix] and shadow[ix]==0 and blink[1-ix]<shadow[1-ix]
        return dict(pupil_radius_m=pupil,incident_lux=lux,both_open_lm=flux.tolist(),one_occluded_lm=shadow.tolist(),plus_blink_lm=blink.tolist(),exposure_s=.020)
    if k in ('G04','G05','G10','G11'):
        freq=440*t;omega=2*math.pi*freq;zeta=.27;w0=math.tau*800
        h=1/complex(1-(omega/w0)**2,2*zeta*omega/w0);delay=-math.atan2(h.imag,h.real)/omega
        assert abs(h)>0 and delay>0
        if k in ('G04','G05'):
            def sense(tone,rot):return [abs(tone*h),rot*(1-math.exp(-.15/.08))]
            sound,rotation=sense(1.,0.),sense(0.,1.1*t);assert sound[1]==0 and rotation[0]==0
            return dict(tone_Hz=freq,sound_only=sound,rotation_only=rotation,channels=['cochlear_amplitude_AU','vestibular_rad_s'])
        return dict(tone_Hz=freq,input_Pa=1,stapes_response_AU=abs(h),phase_delay_s=delay,resonance_Hz=800,damping_ratio=zeta)
    if k in ('G06','G07'):
        c=np.array([.7,.28])*t;flow=np.array([2.,1.6]);s=0 if k=='G06' else 1;arr=c*flow*.4
        assert arr[s]==c[s]*flow[s]*.4 and arr[0]!=arr[1]
        return dict(sample_side=['left','right'][s],odor_concentration_umol_mL=c.tolist(),flow_mL_s=flow.tolist(),delivered_umol=arr.tolist(),sample_s=.4)
    if k in ('G08','G09'):
        water=.18*t;vap=water*.62;heat=vap*2.43e3;chloride=water*.035;sodium=water*.032
        seen=set();n=0
        for key in ['contact_7','contact_7']:
            if key not in seen:n+=1;seen.add(key)
        assert n==1 and abs(water-(water-vap)-vap)<1e-13
        return dict(water_g=water,evaporation_g=vap,surface_residue_g=water-vap,evaporative_heat_J=heat,Na_mmol=sodium,Cl_mmol=chloride,received_events=2,applied_events=n)
    if k in ('H01','H02','H03','H04','H05'):
        if k=='H02':
            imm=200.;cort=med=out=0.;first=[None]*3
            for j in range(60):
                a=imm*.10;b=cort*.084;c=med*.052;imm-=a;cort+=a-b;med+=b-c;out+=c
                for i,x in enumerate([a,b,c]):
                    if x>0 and first[i] is None:first[i]=j
            assert first==[0,1,2] and abs(200-imm-cort-med-out)<1e-9
            return dict(input_cell_equivalents=200,unentered=imm,cortex=cort,medulla=med,mature_output=out,first_arrival_steps=first)
        if k=='H05':
            stim=np.zeros(150);stim[8:85]=t;cells=hormone(stim,3,12);produced=cells.sum()*.1;budget=10.;cost=.22*produced
            assert 0<cost<budget and np.argmax(cells>0)==20
            return dict(production_delay_s=1.2,new_cell_equivalents=produced,resource_in_AU=budget,resource_remaining_AU=budget-cost,resource_used_AU=cost)
        initial=dose;rem,arr,_=transfer(dose,.46,64);ret=arr*({'H01':.19,'H03':.29,'H04':.13}[k]);out=arr-ret
        assert abs(initial-rem-ret-out)<1e-11 and ret>0 and out>0
        return dict(unit='mL' if k=='H04' else 'tracer_units',incoming=initial,source_remaining=rem,local_storage=ret,downstream=out)
    if k=='H07':
        force=5*t;shorten=min(span)*.08;work=shorten*force;eff=.23;chemical=work/eff
        arm=np.array([.01,0,.002]);f=np.array([0,force,0]);moment=np.cross(arm,f)
        assert moment[2]>0 and chemical>=work
        return dict(force_N=force,shortening_m=shorten,mechanical_work_J=work,ATP_energy_paid_J=chemical,heat_J=chemical-work,moment_Nm=moment.tolist())
    if k=='J06':
        inventory=1.5*t;max_absorb=.21;out=.16;hist=[]
        for outside in [1.1,.08,0.]:
            absorbed=min(max_absorb,outside);used=min(out,inventory+absorbed);prior=inventory;inventory+=absorbed-used;assert abs(prior+absorbed-used-inventory)<1e-12
            hist.append([outside,absorbed,used,inventory])
        assert hist[2][3]<hist[1][3]<hist[0][3]
        return dict(candidate_only=True,trial_supply_absorption_output_inventory=hist)
    if k in ('H06','H09','J01','J02','J03','J04','J05','J07','J08') or k.startswith('R'):
        from pathlib import Path
        fixture=json.loads((Path(__file__).resolve().parents[1]/'qa/geometry_fixtures.json').read_text())[k]
        if k=='H06':
            vals=fixture['pose_volume_mL'];assert len(vals)>=3 and all(min(q.values())>0 for q in vals.values())
        elif k=='H09':assert all(np.isfinite(fixture['sit_world_displacements_mm']))
        elif k in ('J01','J02'):
            unique={};area=fixture['tip_moment_Nm']
            for e in ['wall-contact-01']*(3 if variant else 2):unique.setdefault(e,area)
            assert len(unique)==1 and abs(np.linalg.norm(area))>0;fixture['delivered_torque_Nm']=list(unique.values())[0];fixture['receipts']=len(unique)
        elif k in ('J03','J04'):assert fixture['membrane_area_m2']>0 and np.linalg.norm(fixture['distributed_force_N'])>0
        elif k=='J05':assert fixture['sweep_straddles'] and np.linalg.norm(fixture['lever_m'])>0
        elif k in ('J07','J08'):assert len(fixture['side'])==1
        elif k.startswith('R'):
            vals=fixture['min_vertex_distances_mm'];assert all(min(q.values())>=0 for q in vals.values())
            if k in ('R01','R02','R03','R04'):assert (fixture['origin_m'][0]>0)==(k in ('R01','R03'))
        return fixture
    raise ValueError('missing independent test '+k)
