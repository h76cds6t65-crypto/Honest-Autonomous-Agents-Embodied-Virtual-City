"""Independently save/reopen a tissue and test its mesh, communicating lumen, motion and engineering contract."""
from pathlib import Path
import json,sys,os
import bpy,numpy as np
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V.parent/'v04/src'))
from fittings import reg,asset as old,evaluated,faces,flags,write,digest,bvh,traverse,PROP,set_view
from modeling import add_obj,shape
from mesh_repair import clean
IDS='B10 G09 H03 H05 H07 H08'.split()
def file(k):return V/'models'/('Q_'+reg()[k]['slug']+'_v05.blend')
def asset(k):return file(k) if k in IDS else old(k)
def volume(v,f):
    p=v-v.mean(0);return abs(float(np.einsum('ij,ij->i',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]])).sum()/6))
def driver(curve,offset=None):
    d=curve.driver;d.type='AVERAGE' if offset is None else 'SCRIPTED';var=d.variables.new();var.name='seat';var.type='CONTEXT_PROP';t=var.targets[0];t.context_property='ACTIVE_SCENE';t.data_path='["'+PROP+'"]';t.use_fallback_value=True;t.fallback_value=0.
    if offset is not None:d.expression=str(float(offset[0]))+' + seat * '+str(float(offset[1]))
def build(k,cache):
    bpy.ops.wm.open_mainfile(filepath=str(old(k)),load_ui=False);sc=bpy.context.scene;root=bpy.data.collections[k+'_'+reg()[k]['slug']];sc.frame_set(1)
    info=json.loads((cache/(k+'.json')).read_text());bpy.context.preferences.filepaths.save_version=0;groups={}
    for o in list(root.all_objects):
        if o.type=='MESH':o.hide_render=True;o.hide_viewport=True;o['v05_reference']=True
    for l in sorted({o['layer'] for o in info['objects']}):
        g=bpy.data.collections.new('05 '+l);root.children.link(g);groups[l]=g
    with np.load(cache/(k+'.npz')) as a:
        for row in info['objects']:
            n=row['name'];v,f,ix=clean((a['v'+n]*.001).astype('f4').astype(float),a['f'+n])
            ob=add_obj(groups[row['layer']],n,v,f,'tissue '+n.split('_')[0],row['source'],row['color']);assert ob.name==n
            ob['v05_tissue']=True;ob['display_layer']=row['layer']
            if 'p'+n in a:shape(ob,'Activation',a['p'+n][ix]*.001,[(1,0),(13,1),(25,0)]);ob['v05_motion']=True
            if 's'+n in a:
                if not ob.data.shape_keys:ob.shape_key_add(name='Rest',from_mix=False)
                key=ob.shape_key_add(name='Seated fit',from_mix=False);key.data.foreach_set('co',np.ascontiguousarray(a['s'+n][ix]*.001,'f4').ravel());driver(key.driver_add('value'));ob['v05_seated']=True;sc[PROP]=0.
    if k=='H08':
        for o in list(root.all_objects):
            if o.get('v05_reference') and o.name.startswith('external intercostal muscle_'):
                o.hide_render=False;o.hide_viewport=False;o['v05_reference']=False;o['v05_tissue']=True;o['display_layer']='atlas'
                info['objects'].append(dict(name=o.name,layer='atlas',source=o.get('source','BodyParts3D FJ1451/FJ1451M')))
    for n,r in info['ports'].items():
        o=bpy.data.objects.new('05 port '+n,None);root.objects.link(o);o.location=np.array(r['point'])*.001;o.empty_display_size=.00015;o['v05_terminal']=n
        if k=='G09':
            skin=json.loads((cache/'skin.json').read_text());d=(np.array(skin['sit']['local_mm'])-np.array(r['point']))*.001
            for i in range(3):driver(o.driver_add('location',i),(r['point'][i]*.001,d[i]))
    sc['v05_design']=json.dumps(info,separators=(',',':'));sc['geometry_revision']='v05';sc.frame_start=1;sc.frame_end=25;sc.frame_set(1);set_view(sc,k)
    points=np.vstack([evaluated(o) for o in sc.objects if o.get('v05_tissue')]);center=(points.min(0)+points.max(0))/2
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':a.spaces.active.region_3d.view_location=center;a.spaces.active.region_3d.view_distance=max(.004,np.ptp(points,axis=0).max()*1.65)
    bpy.ops.wm.save_as_mainfile(filepath=str(file(k)),compress=True)
def flow(rs,block=None):
    nodes=sorted({n for r in rs.values() for n in (r['a'],r['b'])});M=np.zeros((len(nodes),len(nodes)));gs={}
    for n,r in rs.items():
        a,b=nodes.index(r['a']),nodes.index(r['b']);length=np.linalg.norm(np.diff(r['points'],axis=0),axis=1).sum();g=0 if n==block else r['radius']**4/length;gs[n]=g;M[a,a]+=g;M[b,b]+=g;M[a,b]-=g;M[b,a]-=g
    bc=[nodes.index('arteriole'),nodes.index('venule')];u=[i for i in range(len(nodes)) if i not in bc];p=np.zeros(len(nodes));p[bc]=[1,0];p[u]=np.linalg.solve(M[np.ix_(u,u)],-M[np.ix_(u,bc)]@p[bc]);f={n:g*(p[nodes.index(rs[n]['a'])]-p[nodes.index(rs[n]['b'])]) for n,g in gs.items()}
    err=float(max(abs(M[u]@p)));assert err<1e-11 and abs(f['feed']-f['drain'])<1e-11;return f,err
def bench(k,info,obs):
    rs=info['routes']
    if k=='B10':
        a,e=flow(rs);b,d=flow(rs,'exchange_3');assert all(a['exchange_'+str(i)]>0 for i in range(7)) and b['exchange_3']==0 and 0<b['drain']<a['drain']
        return dict(open_paths=7,occluded_path_flow=b['exchange_3'],remaining_flow_fraction=b['drain']/a['drain'],mass_balance_error=max(e,d))
    if k=='G09':
        cases=[]
        for water,h in [(0,.4),(1.,.25),(1.,.85)]:
            evap=water*(1-h);film=water-evap;ions={}
            for ion,amu in [('Na',22.98977),('Cl',35.453)]:
                supply=.009*water*amu/(22.98977+35.453);back=supply*.68;ions[ion]=dict(input_mg=supply,reabsorbed_mg=back,surface_mg=supply-back)
                assert abs(supply-back-ions[ion]['surface_mg'])<1e-12
            assert abs(evap+film-water)<1e-12;cases.append(dict(water_mg=water,evaporated_mg=evap,surface_mg=film,heat_J=evap*2.4,ions=ions))
        assert cases[1]['heat_J']>cases[2]['heat_J'];return dict(path_mm=float(np.linalg.norm(np.diff(rs['secretion_to_pore']['points'],axis=0),axis=1).sum()),cases=cases)
    if k=='H03':
        length=sum(np.linalg.norm(np.diff(r['points'],axis=0),axis=1).sum() for r in rs.values());pool=kept=drained=err=0.
        for t in range(90):
            pool+=float(t<8);release=pool*min(.5,2/length);kept+=.22*release;drained+=.78*release;pool-=release;err=max(err,abs(pool+kept+drained-min(t+1,8)))
        assert err<1e-10 and min(kept,drained,pool)>0;return dict(input=8.,retained=kept,drained=drained,in_transit=pool,max_residual=err)
    if k=='H05':
        rows=[]
        for stim,resource in [(0,6.),(1,6.),(1,0.)]:
            q=np.zeros(5);reserve=resource;issued=0.;first=None
            for tick in range(30):
                n=q[-1];issued+=n;q[1:]=q[:-1];q[0]=min(reserve,.4*stim);reserve-=q[0]
                if first is None and n:first=tick
                assert abs(reserve+issued+q.sum()-resource)<1e-10
            rows.append(dict(stimulus=stim,resources=resource,first_output_tick=first,issued=round(issued,8)))
        assert rows[1]['first_output_tick']==5 and rows[1]['issued']==6 and rows[0]['issued']==rows[2]['issued']==0;return dict(cases=rows)
    if k=='H07':
        sc=bpy.context.scene;o=obs['Perimysial_sleeve_1'];f=faces(o.data);sz=[];vol=[];tips=[]
        for fr in (1,13,25):
            sc.frame_set(fr);v=evaluated(o)*1000;sz.append(float(np.ptp(v[:,2])));vol.append(volume(v,f));tips.append([float(evaluated(obs['Working_tendon_'+s])[:,2].min() if s=='inferior' else evaluated(obs['Working_tendon_'+s])[:,2].max()) for s in ['inferior','superior']])
        ratio=sz[1]/sz[0];delta=abs(vol[1]/vol[0]-1);tip=float(np.max(abs(np.array(tips)-tips[0]))*1000);assert .89<ratio<.93 and delta<.002 and tip<.0001
        w=.8*(sz[0]-sz[1])*.001;return dict(axial_length_ratio=ratio,relative_volume_change=delta,tip_shift_mm=tip,illustrative_work_J=w,energy_input_J=w/.25,heat_J=w/.25-w)
    a=info['attachments'];assert len(a)==204 and len({(r['upper'],r['lower']) for r in a})==22
    return dict(rib_pairs=22,representative_bundles=len(a),anchors=2*len(a),span_mm=[min(r['gap_mm'] for r in a),max(r['gap_mm'] for r in a)])
def check(k,mode,cache):
    bpy.ops.wm.open_mainfile(filepath=str(file(k)),load_ui=False);sc=bpy.context.scene;assert sc['component_id']==k and not bpy.data.libraries;sc.frame_set(1)
    info=json.loads(sc['v05_design']);obs={o.name:o for o in sc.objects if o.get('v05_tissue')};assert set(obs)=={r['name'] for r in info['objects']}
    stats={};trees={};meshes=[];ar={}
    for i,(n,o) in enumerate(obs.items()):
        v=evaluated(o);f=faces(o.data);c,_=flags(v,f);assert not any(c.values()),(k,n,c);stats[n]=dict(triangles=len(f),**c);trees[n]=bvh(v,f)
        ar['v'+str(i)]=v*1000;ar['f'+str(i)]=f;meshes.append(dict(index=i,name=n,layer=o['display_layer'],rgb=list(o.active_material.diffuse_color[:3])))
    paths={}
    for n,r in info['routes'].items():
        line=np.array(r['points'])*.001;v=traverse(line,trees[r['owner']]);assert not v['crossings'] and v['min_mm']>.018,(k,n,v)
        if k=='H03':assert traverse(line,trees['Reniform_capsule'])['crossings']==0
        paths[n]=v
    for n,r in info['ports'].items():
        v=traverse(np.array([r['point'],r['outside']])*.001,trees[r['owner']]);assert not v['crossings'];paths['terminal_'+n]=v
    active=[o for o in obs.values() if o.get('v05_motion')];frames=[]
    if active:
        for fr in ([1,13,25] if mode=='first' else range(1,26)):
            sc.frame_set(fr);frames.append(fr)
            for o in active:
                if fr==1:continue
                c,_=flags(evaluated(o),faces(o.data));assert not any(c.values()),(k,o.name,fr,c)
    sc.frame_set(1);seated=[o for o in obs.values() if o.get('v05_seated')]
    for t in ([.25,.5,.75,1.] if seated else []):
        sc[PROP]=t;sc.update_tag();bpy.context.view_layer.update()
        for o in seated:
            c,_=flags(evaluated(o),faces(o.data));assert not any(c.values()),(k,t,c)
    if seated:sc[PROP]=0.;sc.update_tag();bpy.context.view_layer.update()
    metrics=bench(k,info,obs);write(V/'qa'/(mode+'_'+k+'.json'),dict(id=k,sha256=digest(file(k)),meshes=stats,lumina=paths,motion_frames=frames,seated_objects=len(seated),function=metrics))
    np.savez(cache/('preview_'+k+'.npz'),**ar);write(cache/('preview_'+k+'.json'),meshes);print('CHECKED',mode,k,flush=True)
if __name__=='__main__':
    mode,k,d=sys.argv[sys.argv.index('--')+1:];d=Path(d)
    if mode=='build':build(k,d)
    check(k,'first' if mode in ('first','build') else 'repeat',d)
