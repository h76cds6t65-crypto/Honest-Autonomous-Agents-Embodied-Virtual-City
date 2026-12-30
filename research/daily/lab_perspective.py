# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Read-only analysis of daily/4 and bounded, explicit alternatives. No runtime."""
from collections import Counter,defaultdict
from copy import deepcopy
from ledger import digest
from room import require,integer,PEERS
from lab_inner import DAY


def partition(rows,anchor):
    """Authenticate the archived receipt chain against a separately pinned experiment.
    Only the owner's response, own label and subsequent reflection are linked.
    No old private interpretation is treated as an environmental observation.
    """
    per={p:dict(owner=p,origin=anchor['run'],through=-1,reviews=[],topics=[],attempts=[],
                reflections=[],reports=[]) for p in PEERS}
    signals,notes={},{}
    tail='ROOT'
    t=-1
    size=0
    for row,h in rows:
        require(row['run']==anchor['run'] and row['step']==size and row['parent']==tail
                and digest([tail,row])==h and row['command']['action']=='NO_ACTION','journal')
        size+=1
        tail=h
        o=row['output']
        if o.get('reason')=='OFFLINE_GAP':
            continue
        t+=1
        require(t==o['window'],'simulation sequence')
        for p,item in o['lab'].items():
            a=per[p]
            a['through']=t
            if 'response' in item:
                signals[p,t]=item['response']
            for part in item['entries']:
                require(part['owner']==p and part['at']==t,'author')
                notes[p,part['version']]=part
                if part['kind']=='reflection':
                    a['reflections'].append(t)
                    earlier=notes[p,part['revises']]
                    if earlier['kind']=='hypothesis':
                        when=earlier['source']
                        pulse=signals[p,when]
                        require(when<earlier['at']<t and when==part['source'],'temporal order')
                        a['reviews'].append(dict(owner=p,formed=t,at=when,body=[pulse['fast'],pulse['slow']],
                            provisional=earlier['reading'],origin='revisited private label',receipt=h))
            for z in item['tracks']:
                a['topics'].append([t,z['track'],z['state']])
            if 'within_band' in item:
                feedback=o['study'][p]['evidence']
                a['attempts'].append([t,None if feedback is None else item['within_band']])
            for z in item['revisions']:
                if z['history']['reason']=='synthetic self report':
                    a['reports'].append([t,z['preferred']])
    require(size==anchor['records'] and tail==anchor['tail'],'untrusted prefix')
    return per


def before(a,through):
    require(integer(through,0,a['through']),'unsupported horizon')
    x=dict(owner=a['owner'],origin=a['origin'],through=through)
    for k in ('attempts','topics','reports','reflections','reviews'):
        x[k]=deepcopy([v for v in a[k] if (v['formed'] if k=='reviews' else
                       v if k=='reflections' else v[0])<=through])
    return x


def vocabulary(a,who,body):
    """Distribution over revisited words, conditional on body bins. Never returns world truth."""
    require(who==a['owner'] and len(body)==2,'identity or signal')
    choose=lambda b:(b[0]//4,b[1]//2)
    votes=Counter()
    days=set()
    receipts=set()
    for v in a['reviews']:
        require(v['owner']==who and v['formed']<=a['through'] and v['at']<v['formed'],'foreign or future')
        if choose(v['body'])!=choose(body) or v['receipt'] in receipts:
            continue
        receipts.add(v['receipt'])
        votes[v['provisional']]+=1
        days.add(v['formed']//DAY)
    return dict(counts=dict(votes),days=len(days),kind='association',world_fact=False,
                reading=next(iter(votes)) if len(days)>=3 and len(votes)==1 else 'uncertain')


def candidates(a):
    """A repeated observation track is a possible question, never an obligation."""
    topics=defaultdict(set)
    for at,track,state in a['topics']:
        if state=='dropped':
            topics[track].clear()
        elif state!='dormant':
            topics[track].add(at//DAY)
    choices={track:sorted(days) for track,days in topics.items() if len(days)>=2}
    if any(v is False for _,v in a['attempts']) and len(a['reflections'])>=2:
        choices['revisit errors']=sorted({t//DAY for t,v in a['attempts'] if v is False})
    return choices


def facets(a):
    """Separate evidence; no single maturity level, changed body or mandatory regression."""
    days={t//DAY for t in a['reflections']}
    results=[v for _,v in a['attempts'] if v is not None]
    contributors={t//DAY for t,track,s in a['topics'] if track=='shared' and s not in ('dropped','dormant')}
    return dict(reflection_days=len(days),review_days=len({z['formed']//DAY for z in a['reviews']}),
        last_result=results[-1] if results else None,task_days=len({t//DAY for t,v in a['attempts'] if v is not None}),
        shared_days=len(contributors),reported_preference=a['reports'][-1][1] if a['reports'] else None,
        longitudinal=len(days)>=2 and len({t//DAY for t,v in a['attempts'] if v is not None})>=2)


class Profile:
    """Voluntary self-reports for anonymous experimental branches, isolated from work scores."""
    def __init__(self,who):
        require(who in PEERS,'subject')
        self.who=who
        self.history=[]
        self.topics={}
        self.preferred=None
        self.temporary=None
        self.view={}

    def edit(self,actor,source,op,**data):
        require(actor==self.who==source['owner'],'no proxy author')
        at=source['through']
        require(not self.history or (source['origin']==self.history[-1]['run'] and
                at>=self.history[-1]['at']),'source or time')
        if op in ('open','question','reframe','abandon'):
            k=data.get('topic')
            valid={'open':(None,'abandon'),'question':('open','reframe'),
                   'reframe':('question',),'abandon':('open','question','reframe')}
            require(type(k) is str and self.topics.get(k) in valid[op],'topic transition')
            if op=='open':
                require(k in candidates(source),'no trace')
            require(set(data)==({'topic','text'} if op=='reframe' else {'topic'}),'topic fields')
            if op=='reframe':
                require(type(data['text']) is str and data['text'].strip(),'question')
            self.topics[k]=op
        elif op=='describe':
            require(set(data)=={'ability','comfort','connection','feeling'} and
                    all(v in ('positive','negative','mixed','unsure') for v in data.values()),'axis')
            self.view=data.copy()
        elif op in ('prefer','temporary'):
            require(self.view and set(data)=={'form'} and data['form'] in ('Q','S','M',None),'preference')
            require(self.temporary is None,'resolve prior temporary report')
            if op=='temporary':
                require(any(v is False and 0<=at-t<=DAY for t,v in source['attempts']),'no recent setback')
                self.temporary=dict(saved=self.preferred,at=at)
            self.preferred=data['form']
        elif op in ('restore','keep'):
            require(not data and self.temporary and self.temporary['at']<at,'no earlier temporary report')
            if op=='restore':
                self.preferred=self.temporary['saved']
            self.temporary=None
        else:
            raise ValueError('unsupported self-report')
        v=dict(at=at,run=source['origin'],evidence=digest(source),actor=actor,op=op,data=data,
               preferred=self.preferred,view=self.view.copy(),prior=digest(self.history[-1]) if self.history else 'ROOT')
        self.history.append(v)
        return deepcopy(v)


class Accord:
    """Offer versions and mood notes are disjoint. No inferred relationships."""
    def __init__(self,a,b):
        require(a in PEERS and b in PEERS and a!=b,'participants')
        self.parties=(a,b)
        self.offers=[]
        self.live=None
        self.pending=None
        self.paused=set()
        self.closed=False
        self._notes={p:[] for p in self.parties}

    def reflect(self,p,word):
        require(p in self.parties and word in ('uncertain','caution','curiosity'),'private')
        self._notes[p].append(word)

    def public(self):
        return deepcopy(dict(live=self.live,pending=self.pending,paused=bool(self.paused),closed=self.closed,
                             versions=self.offers))

    def change(self,p,op,version):
        require(p in self.parties and not self.closed and integer(version,0,1000)
                and version==len(self.offers),'version or actor')
        if op=='propose':
            require(not self.pending and not self.paused,'pending or pause')
            self.pending=dict(by=p,v=version+1)
        elif op in ('accept','decline'):
            require(self.pending and self.pending['by']!=p and not self.paused,'no bilateral offer')
            self.live=self.pending['v'] if op=='accept' else self.live
            self.pending=None
        elif op=='pause':
            self.paused.add(p)
            self.pending=None
        elif op=='resume':
            require(p in self.paused,'cannot resume for another')
            self.paused.remove(p)
        elif op=='exit':
            self.closed=True
            self.live=self.pending=None
        else:
            raise ValueError('unsupported act')
        self.offers.append(dict(actor=p,op=op,seq=version+1,active=self.live))
