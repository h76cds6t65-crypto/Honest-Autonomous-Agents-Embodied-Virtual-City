"""Audit the saved M14 v0.6 evidence, without reconstructing or redistributing scene assets."""
from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, io, json, zipfile

SOURCE='da3fd9bf35e449c706abec36ce69597509ca5ee19c688f1105c6b816b45928eb'
CLIPS={'lace':1,'finger':61,'desk':121}
STEPS=(0,10,24,32,48)
FIVE=('Band','Cuff','CuffFrill','Bows','Flower')
EXTRA=('Puff','PuffFrill','Bishop')
NAMES=tuple('Sleeve_'+tag+'.R' for tag in FIVE+EXTRA)
def check(condition,label):
    if not condition:
        raise ValueError(label)
def decode(path):
    data=path.read_bytes()
    check(hashlib.sha256(data).hexdigest()==SOURCE,'wrong input version')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        def item(key):
            return json.loads(z.read('MoonStudy_M14_v06/'+key+'.json'))
        return {clip:item('test/'+clip) for clip in CLIPS},item('evidence/whole')
def count(value):
    check(type(value) is int and value>=0,'invalid count')
    return value
def audit(clips,whole):
    check(set(clips)==set(CLIPS),'clip set')
    check(set(whole)=={f'{k}_{i}' for k in CLIPS for i in STEPS},'sample grid')
    rows=[]
    for clip,start in CLIPS.items():
        block=clips[clip]
        check(len(block)==49,'frame count')
        for i,record in enumerate(block):
            check((record['trial'],record['i'],record['frame'])==(clip,i,i+start),'duplicate, missing or out-of-order frame')
            partial=record['body_clothing_crossings']
            check(set(partial)==set(NAMES[:5]),'partial component set')
            counts={key:count(value) for key,value in partial.items()}
            scope='5/8'
            if i in STEPS:
                full=whole[f'{clip}_{i}']['body_garment_triangle_crossings']
                check(set(full)==set(NAMES),'full component set')
                check(all(count(full[k])==value for k,value in counts.items()),'shared measurement disagreement')
                counts={key:count(value) for key,value in full.items()}
                scope='8/8'
            state='CROSSING' if any(counts.values()) else ('CLEAR_AT_SAMPLE' if scope=='8/8' else 'UNRESOLVED')
            rows.append(dict(clip=clip,step=i,frame=i+start,scope=scope,state=state,
                             **{name:counts.get(name) for name in NAMES}))
    cells=len(rows)*len(NAMES)
    missing=sum(row[name] is None for row in rows for name in NAMES)
    keyframe=next(row for row in rows if row['frame']==109)
    by_clip={k:dict(Counter(x['state'] for x in rows if x['clip']==k)) for k in CLIPS}
    summary=dict(source_sha256=SOURCE,scope='archived body versus right sleeve reports only; no new Blender computation',
                 frames=len(rows),fully_sampled=sum(r['scope']=='8/8' for r in rows),
                 cells=cells,reported=cells-missing,missing=missing,overlapping_checks=len(whole)*5,
                 states=dict(Counter(x['state'] for x in rows)),by_clip=by_clip,frame109=keyframe,
                 unmeasured=['sleeve to sleeve','self-intersection','continuous sweep','contact force'])
    return rows,summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source_zip',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    rows,summary=audit(*decode(a.source_zip))
    a.out.mkdir(parents=True,exist_ok=False)
    with (a.out/'frames.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    text=json.dumps(summary,ensure_ascii=False,indent=2)+'\n'
    (a.out/'summary.json').write_text(text,encoding='utf8')
    print(text)
