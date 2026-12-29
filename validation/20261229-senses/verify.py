# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Run portable interface tests with the standard library. Check summaries independently of raw data access."""
import sys,json
from pathlib import Path
from dataclasses import replace
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'research/senses'))
from streams import Identity,Route,Observation,Intake,Physiology,stamp,tick
from ledger import Journal,Conflict
def reject(error,fn,*args):
    try:fn(*args)
    except error:return
    raise AssertionError('failed to reject')
def ports():
    assert tick(359,240)==tick(1439,960)==tick(180,120,0)
    assert stamp(264,480)==dict(step=264,hz=480,end_s=[53,96],world_completed=66,body_completed=5)
    ident=Identity('demo','Dragon','M','M14','fixture')
    spec=Route('right/index','external','x','a','slider','pad',('mm',),(.001,),2,'fixture')
    second=replace(spec,site='right/middle',source='b')
    assert spec.key!=second.key and spec.shared==second.shared
    row=Observation(ident,spec,480,0,0,(.015,),error_abs=(.002,))
    row2=replace(row,route=second)
    port=Intake(ident,480,[spec,second])
    assert set(port.accept(0,[row2,row,row])[2])=={spec.key,second.key}
    assert port.accept(1,[row,row2])[1:]==({},())
    assert list(port.counts.values())==[1,1]
    assert port.accept(2,[row2,replace(row,values=(.05,))])[1][spec.key]=='conflicting_duplicate'
    assert port.latest[spec.key]==row
    assert port.accept(3,[row,row2])[1][spec.key]=='stale'
    for changes in (dict(resident='Whale'),dict(form='S'),dict(instance='M13'),dict(run='alias'),dict(revision='unbound')):
        err=Intake(ident,480,[spec]).accept(0,[replace(row,owner=replace(ident,**changes))])[1]
        assert err[spec.key]=='routing_or_units'
    for o in (replace(row,route=replace(spec,units=('m',))),replace(row,route=second),
              replace(row,route=replace(spec,source='wrong')),replace(row,error_abs=(-1,)),
              replace(row,arrival=1),replace(row,hz=240),replace(row,status='LOST'),replace(row,sample=0.5),
              replace(row,values=(float('nan'),)),replace(row,values=(None,))):
        p=Intake(ident,480,[spec])
        assert p.accept(0,[o])[1] and not p.latest
    p=Intake(ident,480,[spec]);p.accept(0,[row])
    assert p.accept(1,[replace(row,sample=1,arrival=0)])[1][spec.key]=='impossible_arrival'
    p=Physiology(ident,120)
    assert all(p.read(k,0)=={'status':'UNCONNECTED','value':None} for k in p.slots)
    reject(ValueError,p.bind,'65D','x',[('blood','x','mol')],0)
    slots=p.bind('24-DPB','x',[('site',str(i),'native')for i in range(24)],0)
    missing=p.read('24-DPB',0,[Observation(ident,r,120,0,0,(1,))for r in slots[:-1]])
    assert missing=={'status':'UNKNOWN','value':None}
    j=Journal(':memory:')
    def event(i):return dict(run='demo',step=i,command={'apply_step':i+1,'at':stamp(i,480)})
    reject(Conflict,j.put,event(1))
    receipt,ok=j.put(event(0));assert ok and j.put(event(0))==(receipt,False)
    reject(Conflict,j.put,dict(event(0),modified=True))
    assert j.verify('demo')==(1,receipt)
    j.db.execute("update frames set parent='broken'")
    reject(Conflict,j.verify,'demo')
    j.close()
def results(a):
    assert a['recognition_06']=='FAIL' and not a['adopted']
    z=a['baseline'];t=z['traces'];x=z['counterexamples']
    assert len(t)==34 and sum(r['steps']for r in t.values())==29376
    assert sum(r['stop'] is not None for r in t.values())==6
    assert x['normal']['trigger']==264 and x['normal']['goal']==22
    assert x['hold']['accepted'] and x['hold']['trigger']is None
    for k in ('future','repeat','missing','expired','changed','conflict','stale'):
        assert not x[k]['accepted'] and x[k]['stop']==264 and x[k]['history_at']==263 and x[k]['goal']==16
    assert x['expired']==x['changed']
    src=a['sources'];g=src['legacy']['middle_drag_trace']
    assert g['gap']==[306,334]and g['recontact']==335 and g['released']==540
    assert src['legacy']['middle_drop_live']['unavailable']==1
    assert sum(s['n']for s in src['legacy'].values())==4440
    b=src['physiology']
    assert b['form']=='S'and b['dimensions']==65 and b['dpb_views']==24 and b['rows']==722
    assert b['phase121']==['before_contact','after_jump']
    assert a['recovery']['reopened']==[300,301,864]and a['recovery']['replayed']+a['recovery']['new']==864
    live=a['live']
    assert set(live)=={'normal','future','repeat','conflict','loss300'}
    for key,r in live.items():
        n={'loss300':300,'normal':None}.get(key,264)
        assert r['steps']==864 and r['stop']==n and not r['active_last48']
        assert r['boost_steps']=={'normal':84,'loss300':36}.get(key,0)
        v=r['energy_solver']
        assert v['max_solver_m']<=1e-14 and v['max_cone_N']<=1e-13 and v['excess_J']<=2.1e-14
        assert v['residual_N']<1e-12 and v['total_work_J']>=v['loss_J']+v['end_J']-1e-14
        for finger,p in r['pads'].items():
            q=p['force_uN']
            assert q[str(n or 264)]==live['normal']['pads'][finger]['force_uN'][str(n or 264)]
            if n:
                assert r['reason'] and q[str(n+1)]<q[str(n)] and p['after_minus_lock_uN']<=0 and p['max_stroke_increase_mm']<=0
            else:assert q['265']>q['264'] and r['fresh_markers']==215
        print(key,'stop',n,'slip_um',round(r['avg_slip_um'],4))
    assert live['conflict']['reason']=='pair/markers=conflict'
if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    ports();results(json.loads((here/'results.json').read_text()))
    print('PASS_WITH_SCOPE | interface, transactions and published summaries only')
