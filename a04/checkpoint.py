"""Read-only recovery check for the saved M14 A04 experiments. Standard Python 3."""
from pathlib import Path
import argparse
import csv
from collections import Counter
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
MODELS=('Dragon_M_v14.blend','Dragon_M_v14_A04.blend','Pressure_A04.blend')
STEPS=('scene','motion','poses','kidney','neutral','local','sparse','screen','residual','extended','recovery','moving','pairs')
HOLD=(97,108,114,119,120,147)
SEQ=list(range(97,148))

def need(test,note):
    if not test:
        raise ValueError(note)

def sha(path):
    with path.open('rb') as stream:
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(1048576),b''):
            h.update(block)
    return h.hexdigest()

def frames(rows,wanted):
    keys=[row['frame'] for row in rows]
    missing=sorted(set(wanted)-set(keys))
    need(keys==wanted,f'expected {len(wanted)} ordered frames, got {len(keys)}. First missing {missing[:4]}. Replay from {wanted[0]}')
    return {row['frame']:row for row in rows}

def counts(rows,blocks):
    for r in rows:
        need(r['blocks']==blocks and r['outside']==0 and r['cross']==0,
             'inspect crossing, outside or block count')

def inspect(stage,d,inputs,root):
    base,live,fixture=inputs
    if stage=='poses':
        need((d['baseline'],d['candidate'])==(base,live),'wrong model pair')
        need(sorted(d['poses'])==['1','25','49','73'],'incomplete pose set')
        same=[]
        for key,row in d['poses'].items():
            a,b=row['baseline'],row['candidate']
            need(row['other_meshes_checked']==len(row['other_sha256'])==103 and
                 not row['other_mesh_differences'] and row['wall_unchanged'] and
                 row['same_faces_and_materials'],'compare meshes and wall again')
            need(a['neighbors']==b['neighbors'] and len(a['neighbors'])==103,'neighbor counts changed')
            counts([a,b],8)
            need(b['within']<a['within'] and not any(b[k] for k in ('zero_area','nonmanifold','boundary','winding_conflicts')),'check fold or mesh regression')
            same.append((a['within'],b['within']))
        return f'412 other-mesh comparisons. Within-block pairs {same}'
    need(d['input_sha256']==(fixture if stage in ('local','sparse','residual','extended','recovery') else live),'model digest mismatch')
    if stage=='scene':
        need(d['components']==len(set(d['component_ids']))==104 and d['bones']==30 and len(d['libraries'])==5 and len(d['packed_images'])==2,'scene inventory changed')
        return '104 components, 30 bones, 5 libraries, 2 textures'
    if stage=='motion':
        a=frames(d['integer'],list(range(1,98)))
        b=frames(d['quarter'],[tick/4 for tick in range(176,197)])
        counts(d['integer']+d['quarter'],8)
        need(all(a[i]==b[i] for i in range(44,50)),'overlap conflict')
        return '97 whole frames + 15 extra fractions, 0 wall crossings'
    if stage=='screen':
        need(d['fixture_sha256']==fixture and len(d['frozen_world_mesh_sha256'])==103,'different fixture or neighbor set')
        need(set(map(int,d['frames']))==set(HOLD),'incomplete static screen')
        base_row=d['frames']['97']['distributed']
        flagged=set()
        for row in d['frames'].values():
            for key in ('contact_only','distributed'):
                need(set(row[key])==set(d['frozen_world_mesh_sha256']),'incomplete pair set')
                new={c for c,n in row[key].items() if n and not base_row[c]}
                need(new==set(row[key+'_new']),'inconsistent new-pair list')
                if key=='distributed':
                    flagged.update(new)
        return f'6 samples against 103 frozen meshes. New pairs to review {sorted(flagged)}'
    if stage=='recovery':
        ids=d['ids']
        need(d['vertices']==68516 and ids==sorted(set(ids)) and all(0<=i<d['vertices'] for i in ids),'invalid tracked vertices')
        need(set(d['frames'])=={'147','171','195'},'missing recovery snapshot')
        for k,v in d['frames'].items():
            need(len(v['tracked_mm'])==len(ids) and v['tracked_max_mm']==max(v['tracked_mm'],default=0)
                 and all(0<=a<=v['max_mm'] for a in v['tracked_mm']),'inconsistent tracked displacements')
            need(0<=v['above_0_1_mm']<=d['vertices'] and v['max_gap_to_control_mm']>=0,'invalid recovery values')
        start=d['frames']['147']
        need(start['above_0_1_mm']==len(ids) and all(v>.1 for v in start['tracked_mm']),'wrong selection at 147')
        return f"{len(ids)} vertices tracked. At 195, maximum gap to control {d['frames']['195']['max_gap_to_control_mm']:.6f} mm"
    if stage=='pairs':
        need(d['fixture_sha256']==fixture and set(d['frames'])=={'114','147'},'wrong pair set')
        for row in d['frames'].values():
            need(set(row)=={'H08','F03'},'missing neighbor')
            for part in row.values():
                need(part['common']+part['added']==part['distributed'] and
                     part['common']+part['removed']==part['contact_only'],'face pair counts disagree')
        return 'H08 and F03, same-frame triangle differences at 114 and 147'
    if stage=='moving':
        need(d['fixture_sha256']==fixture,'wrong probe fixture')
        table=frames(d['frames'],SEQ)
        need([fr for fr,r in table.items() if 'wall_and_probe_sha256' in r]==list(HOLD),'missing wall comparison')
        for code,n in (('H08',245),('F03',20)):
            need(all(r[code]['peak_mm']>=0 for r in table.values()),'invalid neighbor displacement')
            for fr in HOLD:
                part=table[fr][code]
                need(part['blocks']==n and all(part[k]>=0 for k in ('contact_only','distributed','cross','outside')),'invalid neighbor measurements')
        return 'H08 and F03, 51 frames each. Six wall and probe comparisons'
    if stage=='residual':
        need(d['vertices']==68516 and set(map(int,d['frames']))==set(HOLD),'incomplete residual samples')
        for r in d['frames'].values():
            for key in ('contact_only','distributed'):
                v=r[key]
                need(0<=v['above_0_5_mm']<=v['above_0_1_mm']<=d['vertices'],'bad threshold counts')
                need(0<=v['median_mm']<=v['p95_mm']<=v['p99_mm']<=v['max_mm'],'invalid quantiles')
        v=d['frames']['147']['distributed']
        return f"Frame 147 residual {v['max_mm']:.6f} mm, {v['above_0_1_mm']} vertices over 0.1 mm"
    wanted={'sparse':[97,108,114],'extended':list(range(97,196))}.get(stage,SEQ)
    table=frames(d['frames'],wanted)
    if stage=='kidney':
        original=frames(json.loads((root/'measurements/pressure.json').read_text()),SEQ)
        counts([r['A04'] for r in table.values()],8)
        counts([r['C01'] for r in table.values()],34)
        for fr,r in table.items():
            need(r['A04_C01_cross']==0 and abs(original[fr]['peak_mm']-r['C01']['peak_mm'])<=1e-5 and
                 abs(original[fr]['shortening_mm']-r['C01']['shortening_y_mm'])<=1e-5,'kidney regression')
        need(table[108]['C01']['fixed_shape_cross']>0,'control did not detect penetration')
        return '51 synchronous frames, original kidney response reproduced'
    if stage=='neutral':
        matched=[i for i,r in table.items() if 'matched_max_mm' in r and 'matched_rms_mm' in r]
        need(matched==[97,108,113,114,119,147] and all(r['probe_y_min_mm']>680 for r in table.values()),'check retracted probe control')
        return f"51 frames, 6 vertex comparisons. Unloaded peak {max(r['no_load_peak_mm'] for r in table.values()):.6f} mm"
    need(table[108]['fixture_overlaps_original_skin'] and table[108]['fixed_shape_cross']>0,'pressure not established')
    counts([r['distributed'] for r in table.values()],8)
    crossed=sum(r['contact_only']['cross']>0 for r in table.values())
    need(crossed>0,'no positive control')
    if stage=='sparse':
        return '97, 108, 114 only. Diagnostic, excluded from sequential results'
    if stage=='extended':
        need(all(abs(table[i]['probe_y_min_mm']-table[147]['probe_y_min_mm'])<.001 for i in range(148,196)),'probe still moving')
        return f"99 consecutive frames. Last residual {table[195]['distributed']['peak_mm']:.6f} mm"
    for fr in HOLD:
        for key in ('contact_only','distributed'):
            need('within' in table[fr][key]['folds'],'missing within-block sample')
    peak=max(r['distributed']['peak_mm'] for r in table.values())
    last=table[147]['distributed']['peak_mm']
    need(0<=last<peak and all(abs(table[i]['probe_y_min_mm']-table[108]['probe_y_min_mm'])<.001 for i in range(108,120)),'check pressure and recovery')
    return f"51 frames. Contact-only crossings in {crossed}. Trial peak {peak:.4f} mm, final {last:.4f} mm"

def finite(node):
    if isinstance(node,dict):
        return all(finite(v) for v in node.values())
    if isinstance(node,list):
        return all(finite(v) for v in node)
    return not isinstance(node,float) or math.isfinite(node)

def check_pairs(path,d,screen):
    need(sha(path)==d['changes_sha256'],'face list digest mismatch')
    expected=Counter()
    for fr,row in d['frames'].items():
        for code,v in row.items():
            for key in ('added','removed'):
                expected[fr,code,key]=v[key]
            for label in ('contact_only','distributed'):
                need(v[label]==screen['frames'][fr][label][code],'face counts differ from screen')
    seen=set()
    actual=Counter()
    with path.open(newline='') as stream:
        for r in csv.DictReader(stream):
            fr,code,key=r['frame'],r['neighbor'],r['change']
            i,j=int(r['A04_triangle']),int(r['neighbor_triangle'])
            tag=(fr,code,i,j)
            need(tag not in seen and 0<=i<137024 and j>=0,'duplicate or invalid triangle pair')
            seen.add(tag)
            need(all(math.isfinite(float(r[c+'_mm'])) for c in 'xyz'),'nonfinite witness point')
            actual[fr,code,key]+=1
    need(actual==expected,'wrong number of added or removed face pairs')


def check(root,results,hashes=True):
    issues=[]
    if hashes:
        try:
            lines=(root/'SHA256SUMS.txt').read_text().splitlines()
            files={}
            for line in lines:
                digest,name=line.split('  ',1)
                path=(root/name).resolve()
                need(path.is_relative_to(root) and name not in files,'invalid manifest path')
                files[name]=digest
                if not path.is_file() or sha(path)!=digest:
                    issues.append('hash '+name)
            required=set(MODELS)|{'a04/results/'+k+'.json' for k in STEPS}
            required.update('a04/'+p for p in (
                'README.md','audit.py','checkpoint.py','replay.py','test_checkpoint.py',
                'build_live.py','build_fixture.py','measure_fixture.py','collect.py','neutral.py',
                'open_scene.py','poses.py','figures.py','residual.py','recovery.py',
                'moving_neighbors.py','neighbor_screen.py','pairs.py','results/pairs.csv','views/A04_section.png',
                'views/A04_folds.png','views/C01_A04_motion.png','views/A04_recovery.png'))
            required.update({'measurements/pressure.json','measurements/portable.json',
                             'tests/cc.c','tests/draw.c','tests/intersect.cpp','tests/contact_motion.py'})
            required.update(k[2:] for k in json.loads((root/'a04/results/scene.json').read_text())['libraries'] if k.startswith('//base/'))
            for name in sorted(required-set(files)):
                issues.append('missing from manifest '+name)
            print('Manifest entries',len(files),'issues',len(issues))
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            issues.append('manifest '+str(exc))
    try:
        inputs=tuple(sha(root/n) for n in MODELS)
    except OSError as exc:
        return issues+[str(exc)]
    loaded={}
    for stage in STEPS:
        try:
            d=json.loads((results/(stage+'.json')).read_text())
            need(finite(d),'nonfinite number')
            summary=inspect(stage,d,inputs,root)
            if stage=='neutral' and 'kidney' in loaded:
                need(all(r['loaded_peak_mm']==k['A04']['peak_mm'] for r,k in zip(d['frames'],loaded['kidney']['frames'])),'loaded run mismatch')
            if stage=='residual' and 'local' in loaded:
                for k in HOLD:
                    for group in ('contact_only','distributed'):
                        need(abs(d['frames'][str(k)][group]['max_mm']-loaded['local']['frames'][k-97][group]['peak_mm'])<1e-8,'residual comparison')
            if stage=='extended' and 'local' in loaded:
                need(d['frames'][:51]==loaded['local']['frames'],'the extended replay has a different 97-147 prefix')
            if stage=='recovery' and 'extended' in loaded:
                for k,v in d['frames'].items():
                    peak=loaded['extended']['frames'][int(k)-97]['distributed']['peak_mm']
                    need(abs(peak-v['max_mm'])<1e-8,'recovery and extended peaks differ')
                if 'residual' in loaded:
                    need(len(d['ids'])==loaded['residual']['frames']['147']['distributed']['above_0_1_mm'],'mismatched recovery selection')
            if stage=='moving' and 'local' in loaded and 'screen' in loaded:
                need(all(abs(a['probe_y_min_mm']-b['probe_y_min_mm'])<1e-5
                         for a,b in zip(d['frames'],loaded['local']['frames'])),'probe path mismatch')
                for code in ('H08','F03'):
                    for key in ('contact_only','distributed'):
                        need(d['frames'][0][code][key]==loaded['screen']['frames']['97'][key][code],'different starting geometry')
            if stage=='pairs' and 'screen' in loaded:
                check_pairs(results/'pairs.csv',d,loaded['screen'])
            loaded[stage]=d
            print('RECORDED',stage,summary)
        except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError,csv.Error) as exc:
            issues.append(stage+' '+str(exc))
    return issues

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--results',type=Path,help='verify a replay instead of the packaged JSON')
    args=parser.parse_args()
    root=args.root.resolve()
    issues=check(root,args.results or root/'a04/results')
    if issues:
        for item in issues:
            print('REVIEW',item)
        sys.exit(1)
    print('Evidence complete for the listed scope. See a04/README.md for open defects.')
