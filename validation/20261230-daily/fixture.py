# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Anonymous counterfactuals only. Never import into a resident's history."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root/'research'/n) for n in ('daily','senses','experience')]
from room import PEERS, boundary
from daybook import Daybook, Conflict, observer


def frame(step, tasks=None, budget=4, allow=True):
    return dict(tasks={} if tasks is None else tasks, boundary=boundary(step),
                budget=budget, grants=['AB'] if allow else [])


def mail(op,k='L'):
    d = dict(op=op, key=k)
    if op == 'send':
        d['target']='B'
    return d


def movement(p,step,channel='motor',dx=20,op=None,revision=0,start=100,wear=1):
    change = None
    if op:
        change = dict(id='book-01',revision=revision,op=op,
                      invitation='L' if op=='lend' else None,
                      from_mm=start,to_mm=start+dx,wear_delta=wear,
                      gates=dict.fromkeys(('permission','reach','force','contact','material'),True))
    intent = {'lend':'transfer','return':'transfer','modify':'modify'}.get(op,'reach')
    evidence = dict(subject=p,sample=step,channels=[channel],measured_mm=dx,
                    expected_mm=dx if channel=='motor' else None,
                    motor_intent=intent if channel=='motor' else None,
                    permit=f'lab-override/{p}/{step}' if channel=='override' else None)
    return dict(op='motion',evidence=evidence,change=change)


def commit(db,f):
    receipt,new = db.submit(db.run,len(db.rows),f)
    assert new and db.tail==receipt
    return db.rows[-1][0]['output']


def agreed(db):
    for i,tasks in enumerate([{'A':mail('send')},{'B':mail('notice')},{'B':mail('accept')}]):
        commit(db,frame(i,tasks))


def collision(db):
    agreed(db)
    return commit(db,frame(3,{'A':movement('A',3,op='lend'),'B':mail('exit')}))


def scenario():
    # Step 24 is the first daylight interval. No transmitted text and no real names.
    tasks = {
        0: {'B':dict(op='settle')},
        1: {'B':dict(op='sleep')},
        18:{'B':dict(op='dream_sample')},
        20:{'A':mail('send')},
        22:{'A':dict(op='inspect',visible=True)},
        30:{'B':dict(op='wake_alarm',recall=True)},
        32:{'B':mail('miss')},
        33:{'B':mail('notice')},
        34:{'B':mail('accept')},
        36:{'A':movement('A',36,op='lend')},
        37:{'B':movement('B',37,'override',20,'move',1,120)},
        38:{'B':movement('B',38,'impact',-10,'move',2,140)},
        39:{'B':movement('B',39,'spinal',20)},
        40:{'B':movement('B',40,'motor',-30,'return',3,130)},
        41:{'B':mail('exit')},
        42:{'A':movement('A',42,'motor',0,'modify',4,100)},
        43:{'C':dict(op='idle')},
    }
    for i in range(96):
        yield frame(i,tasks.get(i),0 if i in (21,31) else 1 if i>=44 else 4)
