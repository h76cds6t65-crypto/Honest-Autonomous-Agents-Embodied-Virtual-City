"""Read-only recovery check for the saved M14 A04 experiments. Standard Python 3."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
MODELS=('Dragon_M_v14.blend','Dragon_M_v14_A04.blend','Pressure_A04.blend')
STEPS=('scene','motion','poses','kidney','neutral','local','sparse','screen')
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
    need(d['input_sha256']==(fixture if stage in ('local','sparse') else live),'model digest mismatch')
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
    table=frames(d['frames'],[97,108,114] if stage=='sparse' else SEQ)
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
            for name in sorted(required-set(files)):
                issues.append('missing from manifest '+name)
            print('Manifest entries',len(files),'issues',len(issues))
        except (OSError,ValueError) as exc:
            issues.append('manifest '+str(exc))
    try:
        inputs=tuple(sha(root/n) for n in MODELS)
    except OSError as exc:
        return issues+[str(exc)]
    for stage in STEPS:
        try:
            d=json.loads((results/(stage+'.json')).read_text())
            need(finite(d),'nonfinite number')
            print('RECORDED',stage,inspect(stage,d,inputs,root))
        except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError) as exc:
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
