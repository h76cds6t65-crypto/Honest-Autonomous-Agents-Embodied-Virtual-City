# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Finite daily/4 comparisons. All records, signals and branch decisions are synthetic."""
from copy import deepcopy
from ledger import digest
from room import PEERS,integer,require,boundary
from study import Study,episode
from lab_inner import (initial,react,rhythm,interest,neglect,selection,propose,draw,note,revise,DAY)
import lab_commons as club

BOOK='red1'
MODEL='daily-four-offline-1'


def conditions(**kwargs):
    default=dict(budget=4,access=True,permit=True,screen=[],gain=800,feedback='OK',
                 calibration=None,offer=None,loaded=[],pulse={},workshop=[],exit=[],report={})
    require(set(kwargs)<=set(default),'not a lab condition')
    default.update(kwargs)
    return default


def validate(f):
    require(f.keys()==conditions().keys() and integer(f['budget'],0,4),'frame')
    for k in ('workshop','exit','loaded'):
        a=f[k]
        require(type(a) is list and all(x in PEERS for x in a) and len(set(a))==len(a),'roster')
    for k,values in [('pulse',('impact','welcome','ambiguous')),('report',('Q','S','M',None))]:
        require(type(f[k]) is dict and all(p in PEERS and v in values for p,v in f[k].items()),k)
    require(all(type(f[k]) is bool for k in ('access','permit')),'grant')
    w=f['screen']
    require(w is None or w==[] or (type(w) is list and len(w)==2 and
            integer(w[0],0,500) and integer(w[1],w[0],500)),'screen')
    require(integer(f['gain'],500,1000) and f['feedback'] in ('OK','unavailable'),'bench')
    require(f['calibration'] is None or integer(f['calibration'],-1,1),'echo')
    require(f['offer'] is None or (integer(f['offer'],-45,45) and f['offer']!=0),'offer')


def private_view(s,requester,owner):
    require(requester==owner and owner in PEERS,'private')
    return deepcopy(s['inner'][owner])


def commons(s):
    return deepcopy(s['panel'])


def remember(n,p,t,kind,**data):
    n['recent']=(n['recent']+[dict(at=t,owner=p,kind=kind,**data)])[-4:]


def prepare_work(n,t,f,log):
    if n['request'] and n['request']['due']<t:
        n['work']['missed_deadline']+=1
        log['expired']=n['request']
        n['request']=None
    # Zero-travel sensor reference. Two consecutive independent windows are necessary.
    if n['lock'] is not None:
        good=f['feedback']=='OK' and f['calibration']==(1 if t%2 else -1)
        n['samples_ok']=(1+int(n['check']==t-1)) if good else 0
        n['check']=t if good else None
        log['echo_good']=good
        if n['samples_ok']==2:
            n.update(lock=None,last_read=None,repair_at=t,diagnosis='needs_recheck',check=None)
            log['echo_recovered']=True


def consider(n,p,t,f,log,seed):
    busy=p in f['loaded']
    if n['miss'] is not None and not busy and n['miss']<t:
        if t-n['miss']<=4 and draw(seed,p,t,'notice',2):
            log['entries'].append(note(n,t,n['miss'],'gap_in_attention','content unknown'))
            n['miss']=None
        elif t-n['miss']>=4:
            n['miss']=None
            log['unnoticed']=True
    if p in f['report']:
        log['revisions'].append(revise(n,t,'synthetic self report',preferred=f['report'][p]))
    if p!='A' or f['offer'] is None or n['request']:
        return
    if busy:
        n['miss']=t
        log['missed_signal']=True
    elif not draw(seed,p,t,'opt',4) or n['fast']>=7:
        n['work']['declined']+=1
        log['declined']=True
    else:
        n['request']=dict(start=t,due=t+8,distance=f['offer'])
        log['accepted']=n['request'].copy()
        n['work']['accepted']+=1
        log['tracks'].append(interest(n,'other',t,'opted in'))


def review(n,t,log):
    h=n['wake_hint']
    if h and t<=h['expires']:
        log['entries'].append(note(n,t,h['from_dream'],'dream','recombined; uncertain'))
        n.update(wake_hint=None,insight=t)
        log['revisions'].append(revise(n,t,'waking reflection',awareness='possible association'))
    else:
        old=n['note']
        log['entries'].append(note(n,t,old['source'],'reflection',
                              'alternative explanation possible',old['version']))
        log['revisions'].append(revise(n,t,'reinterpretation',awareness='uncertain'))


def result(n,p,t,s,out,log):
    decision=log['choice']
    person=out['people'][p]
    if decision=='inspect':
        seen=person['reason']=='OBSERVED'
        n['last_read']=t if seen else None
        if seen:
            if n['diagnosis'] in ('needs_recheck','invalidated'):
                log['rechecked']=n['diagnosis']
                n['diagnosis']=None
            remember(n,p,t,'observed',revision=person['data']['revision'])
    elif decision=='move':
        r=out['study'][p]
        n['last_read']=None
        n['work']['attempts']+=1
        if r['kind']!='practice_result':
            log['blocked']=r['reason']
            return
        n['diagnosis']=r['learning']
        m=r['evidence']
        if m is None:
            n.update(lock=t,check=None,samples_ok=0)
        close=m is not None and abs(m['sensed']-r['goal'])<=4
        log['within_band']=close
        if close:
            n['work']['closed']+=1
        log['request_outcome']=n['request']
        n['request']=None  # never repeat a relative movement after lost feedback
        log['revisions'].append(revise(n,t,'bench feedback',capability='relative slide',
            limitation=None if close else ('feedback missing' if m is None else 'outside band'),
            possibilities=['reobserve','pause'] if not close else ['repeat','change task'],
            confidence='tentative' if close else 'shaken',awareness=r['learning']))
        if m is not None:
            remember(n,p,t,'travel',mm=m['sensed'])
    elif decision=='explore':
        env=out['environment']
        remember(n,p,t,'sky',light=env['daylight_W_m2'],weather=env['weather'])
        log['observation']=n['recent'][-1]
        log['tracks'].append(interest(n,'self',t,log['options'][decision]))
        if n['tracks']['self']['count']==1:
            log['entries'].append(note(n,t,t,'observed','sample of room light'))
    elif decision=='reflect':
        review(n,t,log)


def advance(previous,f,seed):
    core={k:v for k,v in previous.items() if k not in ('inner','panel')}
    inner=deepcopy(previous['inner']) if 'inner' in previous else {p:initial(p) for p in PEERS}
    panel=deepcopy(previous['panel']) if 'panel' in previous else club.empty()
    if 'gap_s' in f:
        s,out=episode(core,f,seed)
        for n in inner.values():
            n.update(last_read=None,check=None,samples_ok=0)
        s.update(inner=inner,panel=panel)
        return s,out
    validate(f)
    t=core['steps']
    require(t<DAY*120,'bounded study')
    seats=[PEERS[(core['slots']+i)%4] for i in range(f['budget'])]
    scene=dict(boundary=boundary(t),budget=f['budget'],rights=[['view','A',BOOK]] if f['access'] else [],tasks={})
    gates=dict(permission=f['permit'],reach=True,contact=True,force=True,material=True)
    fixture=dict(status='OK',enabled=True,feedback=f['feedback'],coupling=f['gain'],gates=gates)
    study,actions,logs={},{},{}
    if 'A' not in seats and inner['A']['lock'] is not None:
        inner['A'].update(check=None,samples_ok=0)
    if not f['access']:
        inner['A']['last_read']=None
    for p in seats:
        n=inner[p]
        log=logs[p]=dict(entries=[],revisions=[],tracks=neglect(n,t),options={},choice=None)
        if p=='A':
            prepare_work(n,t,f,log)
        reaction=react(n,t,f['pulse'].get(p))
        log.update(reaction)
        phase=core['bodies'][p]['rest_status']
        task,details=rhythm(n,p,t,phase,seed)
        if details:
            log['sleep']=details
        if task:
            scene['tasks'][p]=task
            log['body_op']=task['op']
        if task or phase!='awake':
            continue
        if 'interpretation' in reaction:
            z=reaction['interpretation']
            log['entries'].append(note(n,t,z['source'],'hypothesis',z['reading']))
            log['revisions'].append(revise(n,t,'body interpretation',awareness=z['reading']))
        consider(n,p,t,f,log,seed)
        offered=p in f['workshop'] and p not in f['exit']
        join=panel['proposal'] is not None and club.eligible(panel,p,offered)
        write=offered and club.permission(panel,p,t)
        paths=propose(n,t,core.get('prior_light',0),join,write,p=='A' and f['access'],p in f['loaded'])
        act=selection(paths,n,p,t,seed)
        require(act in paths,'outside alternatives')
        log.update(options=paths,choice=act,reason=paths[act],commitment=n['request'] is not None)
        actions[p]=n['last_choice']=act
        if act=='inspect':
            w=f['screen']
            visible=w is not None and (not w or not w[0]<=core['books'][BOOK]['position_mm']<=w[1])
            scene['tasks'][p]=dict(op='inspect',object=BOOK,visible=visible)
        elif act=='move':
            study[p]=dict(op='practice',object=BOOK,assent='free',distance=n['request']['distance'])
        elif act=='idle':
            scene['tasks'][p]=dict(op='idle')
    s,out=episode(core,dict(scene=scene,exercise=study,bench=fixture),seed)
    require(out['scheduler']['resident_slot']==seats,'schedule')
    for p,log in logs.items():
        if 'body_op' in log:
            require(out['people'][p]['reason']=='BODY','sleep transition rejected')
        result(inner[p],p,t,s,out,log)
        s['seen'][p]=s['seen'][p][-1:]
    shared=club.settle(panel,t,f['workshop'],actions,out['environment']['daylight_W_m2'],f['exit'])
    for p,v in shared.items():
        if v['kind']=='contribution':
            logs[p]['tracks'].append(interest(inner[p],'shared',t,'signed revision'))
    s.update(inner=inner,panel=panel)
    out.update(lab=logs,workshop=shared)
    return s,out


class Cycle(Study):
    def __init__(self,path,branch,catalog):
        require(type(branch) is str and branch.startswith('lab/') and len(branch)>4,'lab only')
        super().__init__(path,'lab/'+digest([MODEL,branch]),catalog)

    def prepare(self,frame):
        i=len(self.rows)
        state,out=advance(self.state if i else self.seed,frame,self.run)
        event=dict(run=self.run,step=i,parent=self.tail,input=frame,output=out,
                   state_digest=digest(state),command=dict(at=dict(step=i),
                   action='NO_ACTION',apply_step=i+1))
        return state,event
