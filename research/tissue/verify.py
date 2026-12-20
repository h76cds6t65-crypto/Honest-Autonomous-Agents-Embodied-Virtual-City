# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Verify a fresh result set against the archived pinned-environment reference."""
import hashlib, json, sys
from pathlib import Path

def check(test,message):
    if not test:raise ValueError(message)

def verify(path):
    root=Path(__file__).resolve().parent/'results'
    for name in ['physics','neural','controls','arm','impact','onset']:
        filename=name+'.json'
        check((path/filename).read_bytes()==(root/filename).read_bytes(),filename+' changed in exact replay')
    def read(name):
        return json.loads((path/(name+'.json')).read_bytes())
    physics,nn=read('physics'),read('neural')
    for file,digest in [('trace.csv',physics['trace_sha256']),('reservoir.f64',nn['model_float64_sha256'])]:
        check(hashlib.sha256((path/file).read_bytes()).hexdigest()==digest,file+' drift')
    check(physics['identical_replay'] and len(nn['faults'])==7,'replay or faults')
    check(not read('impact')['plate']['monotone_pointwise'],'counterexample lost')
    onset=read('onset')
    check(sum(v['improved_impulse'] for e in onset.values() for v in e['comparison'].values())==20,'impulse')
    check(not onset['plate']['comparison']['15360']['pointwise_monotone'],'finer counterexample lost')
    for name in ['cpu','benchmark']:
        check(bool(read(name)),'empty variable benchmark')
    print('PASS 6 deterministic reports, trace, synthetic parameters and counterexample. Timings excluded.')
if __name__=='__main__':verify(Path(sys.argv[1]))
