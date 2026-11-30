"""Match the final six independent binaries, two test passes, 104 resolved IDs, 12 assemblies and 96 rendered panels."""
import json,hashlib
from pathlib import Path
V=Path(__file__).resolve().parents[1]
def read(n):return json.loads((V/'qa'/n).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ids='B10 G09 H03 H05 H07 H08'.split();inv=read('inventory.json');systems=read('systems.json');parts={}
    for k in ids:
        a,b=[read(t+'_'+k+'.json') for t in ['first','repeat']]
        assert a['sha256']==b['sha256']==inv[k]['sha256'] and a['function']==b['function'] and a['lumina']==b['lumina'] and a['meshes']==b['meshes']
        assert all(not any(v for n,v in row.items() if n!='triangles') for row in b['meshes'].values())
        parts[k]=dict(working_meshes=len(b['meshes']),lumen_and_terminal_tests=len(b['lumina']),motion_frames=len(b['motion_frames']),sha256=b['sha256'])
    assert not read('tissue_fit.json')['errors'] and not read('posed_interfaces.json')['errors']
    assert max(r['max_mm'] for pose in read('body_readback.json')['poses'].values() for r in pose.values())==0
    assert read('coupling_first.json')==read('coupling_repeat.json')
    for n,r in systems.items():assert sha(V/'systems'/n)==r['sha256']
    for k,r in inv.items():assert sha(V.parent/r['model'])==r['sha256']
    cov=read('multiview.json');assert len(inv)==104 and len(systems)==12 and len(cov)==12 and all(len(r['views'])==8 for r in cov.values())
    rows=['# 104 件器官與功能部件','','各連結指向 v05 裝配實際載入的獨立 Blender 檔。','', '| 編號 | 單體 | 重測紀錄 |','| --- | --- | --- |']
    for k,r in inv.items():
        path=r['model'];url=path[4:] if path.startswith('v05/') else '../'+path
        test='[單體重測](qa/repeat_'+k+'.json)' if k in ids else '[整套複驗](qa/inventory.json)'
        rows.append('| '+k+' | ['+r['name']+']('+url+') | '+test+' |')
    (V/'Components.md').write_text('\n'.join(rows)+'\n')
    out=dict(version='Q49 organs v05',active_ids=104,inherited=98,revised_ids=ids,working_meshes=sum(r['working_meshes'] for r in parts.values()),original_benchmarks=sum(r['original_benches'] for r in inv.values()),assembly_count=len(systems),view_pages=len(cov),view_panels=8*len(cov),components=parts)
    (V/'qa/release.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main()
