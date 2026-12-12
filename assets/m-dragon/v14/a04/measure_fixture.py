"""Open the saved test scene, run both branches with one and the same moving wall."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import Check, bpy, geo, np, hashlib, save, WALL, digest
from build_fixture import CONTROL, PROBE, FIXTURE, FIELD


def replay(model, libs, out, cache, sparse=False, end=147):
    assert model.name == FIXTURE
    bpy.ops.wm.open_mainfile(filepath=str(model.resolve()),use_scripts=False,load_ui=False)
    sc = bpy.context.scene
    obj = next(o for o in sc.objects if o.get('component_id')=='A04')
    probe = sc.objects[PROBE]
    ref = sc.objects[CONTROL]
    assert len(obj.modifiers)==4 and len(ref.modifiers)==3 and obj.data==ref.data
    assert ref.modifiers[1].node_group==obj.modifiers[2].node_group
    assert sc.objects[FIELD].modifiers[0].node_group.nodes['Object Info.010'].inputs['Object'].default_value==probe
    assert (sc.frame_start,sc.frame_end)==(97,147) and sc.render.fps/sc.render.fps_base==24.
    assert all(lib.filepath.startswith('//') and Path(bpy.path.abspath(lib.filepath)).resolve().is_relative_to(model.parent.resolve()) and Path(bpy.path.abspath(lib.filepath)).is_file()
               for lib in bpy.data.libraries)
    assert end in (147,195) and (not sparse or end==147)
    sc.frame_end=end
    for o in (ref,obj,probe,sc.objects[WALL]):
        o.hide_set(False)
    ck = Check(libs)
    rows = []
    sha = hashlib.sha256(model.read_bytes()).hexdigest()
    for fr in ((97,108,114) if sparse else range(97,end+1)):
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        pad = geo(probe,dg)
        p = pad[0]
        w=geo(sc.objects[WALL],dg)
        ck.wall(w)
        row = dict(frame=fr,probe_y_min_mm=float(p[:,1].min()*1000))
        if fr==97:
            rest = geo(ref,dg)
            neutral = ck.mesh(rest)
            still = ck.tree
        if fr==108:
            ctr=.5*(p.min(0)+p.max(0))
            hit=still.ray_cast((ctr[0],.8,ctr[2]),(0,-1,0))[0]
            row['fixture_overlaps_original_skin']=bool(p[:,1].min()<hit.y<p[:,1].max())
            row['probe_center_mm']=(ctr*1000).tolist()
            assert row['fixture_overlaps_original_skin']
        data = {}
        row['fixed_shape_cross']=ck.e.check(neutral,ck.surface)
        for stage,o in [('contact_only',ref),('distributed',obj)]:
            v,f,mi = geo(o,dg)
            assert len(v)==len(rest[0]) and np.array_equal(f,rest[1]) and np.array_equal(mi,rest[2])
            if fr==97:
                assert np.array_equal(v,rest[0])
            m = ck.mesh((v,f))
            displacement = (v.astype('d')-rest[0])*1000
            r = dict(**ck.boundary(m),peak_mm=float(np.linalg.norm(displacement,axis=1).max()),
                     delta_y_min_mm=float(displacement[:,1].min()))
            if fr in (97,108,114,119,120,147,171,195):
                r['folds']=ck.folds(m)[0]
                data[stage]=v
            row[stage]=r
        if data:
            np.savez(cache/f'local_{fr}.npz',**data,faces=f,wall=w[0],wall_faces=w[1],probe=p,probe_faces=pad[1])
        rows.append(row)
        save(out,dict(input_sha256=sha,initial_geometry_sha256=digest(*rest),frames=rows))
        print(fr,round(row['probe_y_min_mm'],3),row['fixed_shape_cross'],
              [(row[s]['cross'],row[s]['outside'],round(row[s]['peak_mm'],4)) for s in ('contact_only','distributed')],flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    model,libs,out,cache=map(Path,args[:4])
    assert args[4:] in ([],['--sparse'],['--extend'])
    cache.mkdir(parents=True,exist_ok=True)
    replay(model,libs,out,cache,sparse='--sparse' in args,end=195 if '--extend' in args else 147)
