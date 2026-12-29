# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Only offline prompts. No action dispatcher is installed."""
from dataclasses import replace
from practice import Context,Routine

def probe(rows):
    scope=Context('fixture','M','index+middle','original','balance')
    cue=Routine(scope)
    options=[cue.suggest(scope,True)]
    for n,t in enumerate(rows):
        # Called only for the replayed original geometry, material and method.
        key=t['trial']
        assert key=='held_history'+str(n)
        value=t['measured_uN']
        assert cue.record(key,scope,value)
        assert not cue.record(key,scope,value)
        options.append(cue.suggest(scope,True))
    assert options==['unformed']*3+['suggest_reuse']
    rewrites=0
    try:cue.record(rows[0]['trial'],scope,[0.,0.])
    except ValueError:rewrites+=1
    assert rewrites==1 and cue.streak==3
    different=[replace(scope,**x)for x in (dict(observer='second'),dict(form='S'),dict(part='thumb'),
                                            dict(material='changed'),dict(task='carry'))]
    assert all(cue.suggest(x,True)=='no_cue'for x in different)
    controls=[cue.suggest(scope,False),cue.suggest(scope,True,healthy=False),cue.suggest(scope,True,veto=True),
              cue.suggest(scope,True)]
    cue.abandon()
    assert not cue.record('new',scope,[1.,1.])
    controls.append(cue.suggest(scope,True))
    assert controls==['no_cue','unavailable','inhibited','suggest_reuse','abandoned']
    control=Routine(scope)
    for i in range(2):control.record(str(i),scope,[1.,1.])
    control.record('miss',scope,[1.,3.])
    for i in range(3):
        assert control.suggest(scope,True)=='unformed'
        control.record('later'+str(i),scope,[1.,1.])
    assert control.suggest(scope,True)=='suggest_reuse'
    control.record('invalid',scope,[1.,1.],False)
    assert control.suggest(scope,True)=='unformed'
    return dict(history=options,controls=controls,different_contexts=len(different),failures_reset=True,
                commands=0,changed_history_rejected=True)
