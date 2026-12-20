# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Synthetic recurrent active-set proposal with a strictly physical acceptance check."""
from collections import Counter
from time import perf_counter,process_time
from pathlib import Path
import sys, hashlib
import numpy as np
from experiment import Patch, plate, save, require

RATE=240
STEPS=RATE*2

def parameters():
    for depth in [.00045,.0007,.00095]:
        for duration in [.07,.14]:
            for hold in [.28,.61]:
                yield (depth,duration,hold,.06 if hold>.4 else .12)

def features(m,y,d):
    return np.r_[1000*y, 1000*d.min(),1000*d.max(),1000*d.mean(),
                 1000*m.top_u.mean(),m.top_v.mean()*25,
                 m.pressure_force.sum(),1000*m.top_z.mean(),1.]

class Reservoir:
    def __init__(self):
        rng=np.random.default_rng(20261220)
        self.A=rng.normal(size=(32,9))*.55
        W=rng.normal(size=(32,32))
        self.W=W*(.65/np.linalg.norm(W,2))
        self.reset()

    def reset(self):
        self.state=np.zeros(32)

    def embedding(self,x):
        self.state=np.tanh(self.A@x+self.W@self.state)
        return np.r_[x,self.state]

    def fit(self):
        X=[];Y=[]
        m=Patch(4,1/RATE)
        for args in parameters():
            self.reset()
            m.reset()
            for j in range(STEPS):
                height=plate((j+1)/RATE,*args)
                # Observe the unconstrained predictor, then obtain the teacher's physics label.
                def observe(p,y,d):
                    X.append(self.embedding(features(p,y,d)))
                    return p.previous.copy()
                m.step(height,predictor=observe)
                Y.append(m.last_mask.copy())
        x=np.asarray(X)
        self.V=np.linalg.solve(x.T@x+1.e-3*np.eye(x.shape[1]), x.T@np.array(Y,float))
        self.reset()
        return len(X)

    def __call__(self,m,y,d):
        if (not m.flat_standard or len(d)!=25 or m.h!=1/RATE
            or not -.00095<=y<=.00035):
            raise ValueError('out_of_domain')
        x=features(m,y,d)
        if not np.isfinite(x).all() or abs(x[5])>1.5 or x[6]>2.5:
            raise ValueError('out_of_domain')
        score=self.embedding(x)@self.V
        if not np.isfinite(score).all() or max(abs(score))>2.:
            raise ValueError('unstable')
        return score>.5

def bench(predictor=None,cache=True,count=1):
    m=Patch(4,1/RATE,cache=cache)
    times=[];cpu=[];states=[];events=Counter()
    for repeat in range(count):
        if hasattr(predictor,'reset'):predictor.reset()
        m.reset()
        a=perf_counter()
        c=process_time()
        for i in range(1,STEPS+1):
            m.step(plate(i/RATE),predictor=predictor)
            if repeat==0:
                states.append(np.r_[m.u,m.p])
                events[m.nn_status]+=1
        cpu.append(1000*(process_time()-c)/STEPS)
        times.append(1000*(perf_counter()-a)/STEPS)
    return np.array(states),dict(events),dict(wall_ms_per_step=times[1:],cpu_ms_per_step=cpu[1:])

def produce(out):
    out.mkdir(exist_ok=True,parents=True)
    nn=Reservoir()
    t=perf_counter()
    rows=nn.fit()
    timing=dict(train_s=perf_counter()-t)
    report=dict(rows=rows,train_cases=list(parameters()),test_case=[.0008,.10,.50,.08],
                is_original_TITS=False,identity='Project-only recurrent contact proposal, synthetic labels',
                model_shapes=[list(x.shape) for x in [nn.A,nn.W,nn.V]],
                model_float64_sha256=hashlib.sha256(b''.join(x.astype('<f8').tobytes() for x in (nn.A,nn.W,nn.V))).hexdigest())
    payload=b''.join(x.astype('<f8').tobytes() for x in (nn.A,nn.W,nn.V))
    (out/'reservoir.f64').write_bytes(payload)
    require(hashlib.sha256((out/'reservoir.f64').read_bytes()).hexdigest()==report['model_float64_sha256'],'weights')
    require(tuple(report['test_case']) not in list(parameters()),'held out')
    base,_,timing['physics_cached']=bench(count=8)
    for key,f,cache in [('physics_uncached',None,False),('recurrent',nn,True)]:
        obs,events,timing[key]=bench(f,cache,count=8)
        err=np.abs(obs-base)
        require(err.max()<1e-9,'solver drift')
        report[key]=dict(events=events,max_displacement_difference_mm=float(err[:,:-25].max()*1000),
            max_nodal_force_difference_N=float(err[:,-25:].max()))
    # Explicit fault injection at a held contact, with identical state before each attempt.
    def failed(m,y,d):raise RuntimeError('inference_failure')
    def damaged(packet,y,d):
        packet.top_v[:]=np.inf
        packet.pressure_force[:]=np.nan
        packet.previous[:]=False
        d[:]=0.
        raise TypeError('malformed_result')
    controls=dict(input_corruption=damaged,exception=failed,nan=lambda m,y,d:np.full(d.shape,np.nan),
           wrong_shape=lambda m,y,d:np.zeros((2,),bool),zero_contacts=lambda m,y,d:np.zeros(len(d),bool))
    results={}
    for k in [*controls,'out_of_domain','corrupt_weights']:
        model=Patch(4,1/RATE)
        other=Patch(4,1/RATE)
        for i in range(1,100):
            model.step(plate(i/RATE))
            other.step(plate(i/RATE))
        y=-.001 if k=='out_of_domain' else plate(100/RATE)
        fn=controls.get(k,nn)
        nn.reset()
        old=nn.V
        if k=='corrupt_weights':nn.V=np.full_like(old,np.nan)
        model.step(y,predictor=fn)
        other.step(y)
        nn.V=old
        require(model.nn_status.startswith('fallback_'),'fault not caught '+k)
        for field in ['u','v','z','p']:
            require(np.array_equal(getattr(model,field),getattr(other,field)),'fallback drift')
        results[k]=model.nn_status
    report['faults']=results
    report['production_default']='physics_cached'
    for key in ('physics_cached','physics_uncached','recurrent'):
        timing[key]['median_wall_ms_per_step']=float(np.median(timing[key]['wall_ms_per_step']))
    save(out/'neural.json',report)
    save(out/'benchmark.json',timing)
    print(report['recurrent'],results)
    print({k:round(v['median_wall_ms_per_step'],5) for k,v in timing.items() if isinstance(v,dict)})
if __name__=='__main__':produce(Path(sys.argv[1]))
