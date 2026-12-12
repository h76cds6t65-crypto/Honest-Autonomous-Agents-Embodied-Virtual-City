"""Run the saved tests in separate Blender processes. Resume only complete stages."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
from checkpoint import ROOT, MODELS, STEPS, HOLD, inspect, sha, finite

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path,help='new or partially completed working directory')
    p.add_argument('--only',nargs='+',choices=STEPS)
    p.add_argument('--figures',action='store_true',help='also create the measurement plates')
    p.add_argument('--draw-python',default=sys.executable,help='Python with numpy, scipy and Pillow')
    args=p.parse_args()
    base,live,fixture=(ROOT/k for k in MODELS)
    work=args.output.resolve()
    here=Path(__file__).resolve().parent
    if work==ROOT or work==here or work.is_relative_to(here/'results'):
        p.error('Choose a separate working directory to protect the published results')
    results=work/'results'
    cache=work/'cache'
    tests=ROOT/'tests'
    for path in (results,cache,work/'views'):
        path.mkdir(exist_ok=True,parents=True)
    def run(*cmd):
        subprocess.run([str(x) for x in cmd],check=True)
    def bpy_job(script,*params):
        run(sys.executable,here/script,'--',*params)
    env=os.environ
    env['PYTHONDONTWRITEBYTECODE']='1'
    env['OPENBLAS_NUM_THREADS']='1'
    run('c++','-std=c++17','-O3','-fPIC','-shared',tests/'intersect.cpp','-o',work/'check.so')
    run('cc','-O3','-fPIC','-shared',tests/'cc.c','-o',work/'components.so')
    hashes=tuple(sha(f) for f in (base,live,fixture))
    # A stale output cannot be reused across model, rig library or source changes.
    sources=[*sorted((ROOT/'base').glob('*.blend')),*sorted(here.glob('*.py')),
             *sorted(tests.glob('*.py')),tests/'intersect.cpp',tests/'cc.c',
             ROOT/'measurements/pressure.json', ROOT/'measurements/portable.json']
    inputs={str(f.relative_to(ROOT)):sha(f) for f in sources}
    inputs.update(dict(zip(MODELS,hashes)))
    wanted=set(args.only or STEPS)
    if args.figures:
        wanted.update(('poses','local','neutral','recovery'))
    if 'neutral' in wanted:
        wanted.add('kidney')
    if 'recovery' in wanted:
        wanted.add('extended')
    if {'moving','pairs'} & wanted:
        wanted.add('screen')
    if {'screen','residual','extended'} & wanted:
        wanted.add('local')
    need_cache={
        'local':[cache/f'local_{i}.npz' for i in HOLD],
        'kidney':[cache/f'kidney_{i}_A04.npz' for i in (97,108,113,114,119,147)],
        'extended':[work/'extended'/f'local_{i}.npz' for i in (97,147,171,195)],
        'poses':[cache/(phase+'_49.npz') for phase in ('baseline','candidate')]}
    for stage in STEPS:
        if stage not in wanted:
            continue
        target=results/(stage+'.json')
        receipt=work/(stage+'.done.json')
        def records():
            evidence=json.loads(target.read_text())
            if not finite(evidence):
                raise ValueError('non-finite measurement')
            summary=inspect(stage,evidence,hashes,ROOT)
            used=[target,*need_cache.get(stage,[])]
            if stage=='neutral':
                used.append(results/'kidney.json')
                used.extend(need_cache['kidney'])
            elif stage in ('screen','residual','extended','moving','pairs'):
                used.append(results/'local.json')
                used.extend(need_cache['local'])
            if stage in ('moving','pairs'):
                used.append(results/'screen.json')
            if stage=='pairs':
                used.append(results/'pairs.csv')
                if sha(used[-1])!=evidence['changes_sha256']:
                    raise ValueError('face pair list digest mismatch')
            if stage=='recovery':
                used.append(results/'extended.json')
                used.extend(need_cache['extended'])
            if stage=='extended':
                if evidence['frames'][:51]!=json.loads((results/'local.json').read_text())['frames']:
                    raise ValueError('extended run differs from the first 51 samples')
            return {'inputs':inputs,'outputs':{str(f.relative_to(work)):sha(f) for f in used},'summary':summary}
        if receipt.exists():
            try:
                if json.loads(receipt.read_text())==records():
                    print('REUSE',stage,flush=True)
                    continue
            except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError):
                pass
        print('REPLAY',stage,flush=True)
        if stage=='scene':
            bpy_job('open_scene.py',ROOT,target)
        elif stage=='motion':
            for name,lo,hi,step in [('motion',1,97,1),('quarters',44,49,4)]:
                run(sys.executable,tests/'contact_motion.py','--',live,work/'check.so',
                    work/'components.so',work/name,lo,hi,'A04','--substeps',step)
            run(sys.executable,here/'collect.py',live,work,target)
        elif stage=='poses':
            for model,kind in [(base,'baseline'),(live,'candidate')]:
                bpy_job('poses.py',model,work,cache,target,kind)
        elif stage=='kidney':
            bpy_job('audit.py',live,work,target,cache)
        elif stage=='neutral':
            bpy_job('neutral.py',live,target,cache,results/'kidney.json')
        elif stage=='local':
            bpy_job('measure_fixture.py',fixture,work,target,cache)
        elif stage=='sparse':
            bpy_job('measure_fixture.py',fixture,work,target,work/'jump','--sparse')
        elif stage=='screen':
            bpy_job('neighbor_screen.py',live,work,cache,results)
        elif stage=='residual':
            run(sys.executable,here/'residual.py',cache,results)
        elif stage=='extended':
            bpy_job('measure_fixture.py',fixture,work,target,work/'extended','--extend')
        elif stage=='recovery':
            run(sys.executable,here/'recovery.py',work/'extended',results)
        elif stage=='moving':
            bpy_job('moving_neighbors.py',live,work,cache,results)
        elif stage=='pairs':
            bpy_job('pairs.py',live,work,cache,results)
        record=records()
        tmp=receipt.with_suffix('.tmp')
        tmp.write_text(json.dumps(record,indent=1)+'\n')
        tmp.replace(receipt)
        print('RECORDED',stage,record['summary'],flush=True)
    if args.figures:
        run('cc','-O3','-fPIC','-shared',tests/'draw.c','-lm','-o',work/'draw.so')
        run(args.draw_python,here/'figures.py',cache,results,work/'views',work/'draw.so','poses','section','kidney','recovery')

if __name__=='__main__':
    main()
