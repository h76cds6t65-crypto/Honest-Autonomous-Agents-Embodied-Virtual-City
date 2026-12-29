# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Inspect a committed step. A group's members share their origin and do not give independent votes."""
from collections import defaultdict
from streams import stamp
import json,gzip,sys

def explain(events,i):
    if type(i)!=int or not 0<=i<len(events):raise IndexError(i)
    config=events[0]['config']; cur=events[i]; hz=config['hz']; cmd=cur['command']
    if cmd['apply_step']!=i+1 or cur['step']!=i:raise ValueError('order')
    groups=defaultdict(list)
    for spec,(sample,receipt,values,status,flags)in zip(config['routes'],cur['source'],strict=True):
        key=[spec['site'],spec['name']]
        groups[spec['shared']].append(dict(route=spec,values=values,flags=flags,status=status,
            sample=stamp(sample,hz),first_available=stamp(receipt,hz),age_ticks=i-sample,
            delivery_ticks=receipt-sample,arrival_kind='simulated',error_abs=None,
            new_admission=key in cmd['used'],batch_accepted=cmd['accepted']))
    def result(row):
        return dict(at=stamp(row['step'],hz),stimulus_N=row['stimulus_N'],position_mm=row['location_mm'],
                    reaction_uN=[p['normal_uN']for p in row['pads']])
    after=events[i+1]if i+1<len(events)else None
    if after and (after['observed_after']!=i or after['run']!=cur['run']):raise ValueError('missing link')
    return dict(identity=config['owner'],before_command=result(cur),observations=groups,
                decision=cmd,actuation_interval_start=cmd['at']['end_s'],
                outcome=result(after)if after else None)
if __name__=='__main__':
    with gzip.open(sys.argv[1])as f:print(json.dumps(explain(json.load(f),int(sys.argv[2])),indent=2))
