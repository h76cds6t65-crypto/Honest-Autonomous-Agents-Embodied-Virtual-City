# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Independent acceptance checks. Publish aggregates, never the raw geometry."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
def require(ok,label):
    if not ok:raise ValueError(label)
def verify(folder):
    def read(f):return json.loads((folder/(f+'.json')).read_bytes())
    a,b,c,d=map(read,('report','blender','crossings','sole'))
    ref=read('ref')
    cost=read('cost')
    require(cost['http']==200 and cost['title']=='Humanoit Editor','static page')
    require(len(ref['vertices'])==3132 and len(ref['triangles'])==6192,'synthetic mesh')
    require(a['binding']==[146]*5+[121,48,145],'binding')
    require(np.allclose(a['sizes'],[[.096,.095,.260],[.0864,.095,.234]],atol=1e-7,rtol=0),'scale')
    require([t['k'] for t in a['excursions']]==list(range(2,7)) and
            all(t['leak_mm']<.001 and t['peak_mm']>5 for t in a['excursions']),'five toes')
    load=a['load']
    require([t['maxWeight'] for t in load]==[0,.5,1,0,1,0] and load[4]['before']<-.00199 and
        min(t['after'] for t in load)>=-1e-8 and load[3]['active']==0 and load[0]==load[-1] and
        load[2]['maxDelta_mm']>load[1]['maxDelta_mm']>0,'plantar control')
    for name,t in b.items():
        require(t['vertices']==1044 and t['triangles']==2064 and t['max_error_m']<1e-6 and
                abs(t['ground_m'])<1e-6 and t['edge_incidence_two'] and t['oriented_topology_equal'],'import')
    require(b['obj']['armatures']==0 and b['glb']['joints']==7 and b['glb']['weights_max_error']<1e-6 and
            len(b['glb']['flexion'])==5 and max(b['glb']['flexion'])<1e-6,'GLB')
    require(c['foot_self']==0 and c['free']['positive_samples']==[61,0] and c['supported']['total']==[0,0]
        and all(len(c[key]['pairs'])==len(a[key]['frames'])==61 for key in ('free','supported')),'panel transverse intersections')
    require(min(a['supported']['series'])>0,'skin gap')
    require(len(d['transfer'])==43 and len(d['cases'])==8 and d['warm_iterations']<d['cold_iterations'] and
            d['force_drift_N']<1e-6 and not d['calibrated'],'solver comparison')
    cases=list(d['cases'].values())+d['transfer']
    require(all(abs(t['reaction_N']-t['load_N'])<1e-6 and t['cop_error_m']<1e-9 and t['min_gap_m']>-1e-10
                and t['fraction']<.6 for t in cases),'balance')
    require(abs(d['friction'][6]['shear_N']-144)<1e-6 and
        max(abs(t['energy_residual_J']) for t in d['friction'])<1e-12,'shear')
    return dict(evidence='VERIFIED_OFFLINE',acceptance='PASS_WITH_SCOPE',native_character='BLOCKED',live_sensing='NOT_RUN',
        units='SI except where noted',fixture='synthetic left foot, six separate closed shells',size_xyz_m=a['sizes'],
        blender=b,pose=a['excursions'],displacement_proxy=load,cloth=dict(samples=61,free_pairs=c['free']['total'],
        supported_pairs=c['supported']['total'],min_supported_sample_gap_mm=min(a['supported']['series']),
        continuous='NOT_RUN'),support=d['cases'],transfer=dict(samples=len(d['transfer']),force_drift_N=d['force_drift_N'],
        iterations=[d['cold_iterations'],d['warm_iterations']]),slip_8mm=d['friction'][6],
        reference_sha256={f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in
        ('foot.glb','foot.obj','ref.json','report.json','blender.json','sole.json','crossings.json')})
if __name__=='__main__':
    folder=Path(sys.argv[1])
    report=verify(folder)
    (folder/'summary.json').write_text(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
    if len(sys.argv)>2:require(report==json.loads(Path(sys.argv[2]).read_bytes()),'exact deterministic evidence drift')
    print('PASS_WITH_SCOPE synthetic foot, discrete panel, synthetic loading, rig transfer')
