# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""An isolated single-intention replay. Guidance only, no writes to resident data."""
from focus import Focus
from cues import Cues
from sequence import Identity
from recheck import inspect_pair

BRANCHES=('observe','delay','abandon','no_task','revoked','no_budget','missed')

def review(folder,forecast,first,read_next,branch,*,status='OK'):
    """One predeclared episode. First-window safety needs no attention or task."""
    if branch not in BRANCHES:raise ValueError('branch')
    initial=inspect_pair(forecast,first,status)
    if not initial['cue'] or branch=='no_task':
        return dict(first=initial,outcome='no_task' if branch=='no_task' else 'no_cue',
                    new_samples=0,command='NO_ACTION')
    folder.mkdir()
    owner=Identity('lab','observer','M','balance','03')
    def open_pair():
        f=Focus(folder/'focus.db',owner,2 if branch=='no_budget' else 3)
        return f,Cues(folder/'cue.db',f)
    f,c=open_pair()
    def operation(key,t,kind,ref=None):
        return c.event(owner,key,t,kind,permit=True,ref=ref)
    def fail():raise AssertionError('duplicate was sampled')
    # This prompt is a fixture input, never an inferred goal or observation of force.
    f.receive(owner,'template',0,'request',permit=True,quality='clear',read=lambda:'review')
    operation('goal',0,'new','template')
    operation('start',1,'activate')
    operation('hold',2,'shelve')
    state=f.receive(owner,'early',227,'pads',permit=True,quality='clear',
                    busy=branch=='missed',read=lambda:initial['cue'])
    operation('trigger',227,'cue','early')
    woke=c.state()=='awakened'
    assert woke==(state=='noticed')
    c.close();f.close()
    f,c=open_pair()
    assert f.receive(owner,'early',227,'pads',permit=True,quality='clear',read=fail)=='duplicate'
    assert operation('trigger',227,'cue','early') in ('duplicate','no_evidence')
    assert (c.state()=='awakened')==woke
    before=f.balance()
    later=None
    if not woke:
        outcome='unnoticed'
    else:
        operation('review',228,'consider')
        if branch=='abandon':
            operation('end',229,'abandon')
            outcome=f.receive(owner,'end',229,'pads',mode='abandon',parent='early',permit=True)
        elif branch=='delay':
            operation('wait',229,'decline')
            outcome='deferred'
        elif branch=='revoked':
            outcome=f.receive(owner,'revoke',229,'pads',mode='revoke',permit=False)
            assert f.recall_source(owner,'early',permit=True) is None
            operation("halt",230,"decline")
        else:
            params=dict(mode='look_again',parent='early',quality='clear',permit=True)
            def check_later():
                pair,quality=read_next()
                return inspect_pair(forecast,pair,quality)
            outcome=f.receive(owner,'late',263,'pads',read=check_later,**params)
            if outcome=='noticed':
                later=f.recall_source(owner,'late',permit=True)['value']
                assert f.receive(owner,'late',263,'pads',read=fail,**params)=='duplicate'
                outcome=('protect' if later['protect'] else
                         'still_stale' if later['stale'] else 'not_repeated')
            operation('hold_again',264,'decline')
    report=dict(first=initial,awakened=woke,outcome=outcome,second=later,
                new_samples=before-f.balance(),intent=c.state(),command='NO_ACTION')
    assert report['new_samples']==int(branch=='observe')
    assert c.state()==('abandoned' if branch=='abandon' else 'shelved')
    c.close();f.close()
    return report
