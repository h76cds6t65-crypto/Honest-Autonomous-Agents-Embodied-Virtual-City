"""Individual construction of the Q urinary and digestive components."""
import numpy as np
import bpy
from common import meshpoints,shape_points,faces,world,inverse,MOUNTS,port,smoothstep
from modeling import set_mesh,add_obj,tube,torus,ellipse,shape,replace_layers
from repair import fix_reference,thin_tube
FILL=[(1,0.),(13,1.),(25,0.)]
def mark(ob,what):ob['v02_feature']=what
def organ_meshes(col):return [ob for ob in col.all_objects if ob.type=='MESH']
def representative(col,name,vf,role):
    ob=add_obj(col,name,*vf,role,'Project v02 / local geometric engineering representation')
    ob['v02_new_feature']=True;mark(ob,name);return ob
def normal_offset(v,f,thickness):
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
    n=np.cross(b-a,c-a)
    sign=np.sign(np.einsum('ij,ij->i',a-v.mean(0),np.cross(b-v.mean(0),c-v.mean(0))).sum()) or 1.
    unit=n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-30)
    uniq,inv=np.unique(v,axis=0,return_inverse=True);idx=inv.ravel()[f]
    normal=np.zeros_like(uniq);edge=np.full(len(uniq),np.inf)
    for j in range(3):
        u=v[f[:,(j+1)%3]]-v[f[:,j]];w=v[f[:,(j-1)%3]]-v[f[:,j]]
        angle=np.arccos(np.clip((u*w).sum(1)/np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(w,axis=1),1e-32),-1,1))
        np.add.at(normal,idx[:,j],unit*angle[:,None]);np.minimum.at(edge,idx[:,j],np.linalg.norm(u,axis=1))
    normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-30)
    return v-sign*(np.minimum(thickness,.16*edge)[:,None]*normal)[inv.ravel()]
def paired(col,thickness=.00016):
    obs=organ_meshes(col);outside=next(ob for ob in obs if ob.get('role')=='anatomy')
    inner=next(ob for ob in obs if ob.get('role')=='inner_reference')
    v=meshpoints(outside.data);f=faces(outside.data)
    inner.shape_key_clear() if inner.data.shape_keys else None
    set_mesh(inner,normal_offset(v,f,thickness),f)
    if outside.data.shape_keys:
        for key in list(outside.data.shape_keys.key_blocks)[1:]:
            target=shape_points(key)
            if key.name=='Filling_cycle':shape(inner,key.name,normal_offset(target,f,thickness),FILL)
    mark(inner,'inward face-normal lumen with local thickness limited by mesh resolution')
    return outside,inner
def gate(width,values,center,inner):
    return smoothstep((width-np.abs(values-center))/(width-inner))
def intestine_patch(col,ob,name,count,style):
    # Select one real interior wall triangle near the middle of the chosen segment.
    v=meshpoints(ob.data);f=faces(ob.data);t=v[f];centers=t.mean(1);a=t[:,1]-t[:,0];b=t[:,2]-t[:,0];area=np.linalg.norm(np.cross(a,b),axis=1)
    o=v.mean(0);dist=np.linalg.norm(centers-o,axis=1)
    pool=np.flatnonzero((area>=np.percentile(area,65))&(dist<=np.percentile(dist,55)))
    i=pool[np.argmax(area[pool])] if len(pool) else np.argmax(area)
    tri=t[i];n=np.cross(a[i],b[i]);n/=np.linalg.norm(n)
    if (n@(centers[i]-o))<0:n=-n
    u=a[i]/np.linalg.norm(a[i]);vv=np.cross(n,u);edge=min(np.linalg.norm(a[i]),np.linalg.norm(b[i]),np.linalg.norm(a[i]-b[i]))
    width=np.clip(edge*.26,.00010,.00056);c=centers[i]-n*width*.42
    vs=[];fs=[];start=0
    for j in range(count):
        pj=c+(j-(count-1)/2)*width*.45*u
        if style=='fold':
            x=np.linspace(-1,1,13);path=pj+x[:,None]*width*.56*vv-n[None,:]*(1-x*x)[:,None]*width*.30
            w,g=tube(path,width*.105,12,True)
        else:
            w,g=ellipse(np.zeros(3),width*np.array([.13,.13,.45 if style=='villus' else .21]),16,10)
            w=pj+w@np.stack([u,vv,n]);w-=n*width*.19
        vs.append(w);fs.append(g+start);start+=len(w)
    obnew=representative(col,name,(np.vstack(vs),np.vstack(fs)),'mucosa_detail')
    obnew['sample_type']='representative local patch, not an organ-wide count'
def ureter(col,key):
    obs=organ_meshes(col);outer=next(ob for ob in obs if ob.get('role')=='anatomy')
    inner=next(ob for ob in obs if ob.get('role')=='inner_reference')
    v=meshpoints(outer.data);f=faces(outer.data)
    for ob in [outer,inner]:
        if ob.data.shape_keys:ob.shape_key_clear()
    orig_inner=normal_offset(v,f,.00012)
    m=MOUNTS[key]['rest'];w=world(v,m)
    idx=np.flatnonzero(w[:,2]<w[:,2].min()+.0004)
    target=np.array([.0051 if key=='C03' else -.0051,.0169,.3332])
    weight=smoothstep((w[:,2].min()+.018-w[:,2])/.018)
    delta=target-w[idx].mean(0);zlow=w[:,2].min()
    w+=weight[:,None]*delta
    v=inverse(w,m);set_mesh(outer,v,f)
    outer['v02_urinary_endpoint_vertices']=idx.tolist()
    inner_world=world(orig_inner,m);inner_weight=smoothstep((zlow+.018-inner_world[:,2])/.018)
    ref=inverse(inner_world+inner_weight[:,None]*delta,m)
    set_mesh(inner,ref,f)
    # A continuous weighted centerline avoids jumps at the old axial bins. z is preserved under the wave.
    z=v[:,2];span=z.max()-z.min();centers=np.linspace(z.min(),z.max(),80);h=span*.055
    weights=np.exp(-.5*((centers[:,None]-z[None,:])/h)**2);cent=weights@v[:,:2]/weights.sum(1)[:,None]
    for ob,p in [(outer,v),(inner,ref)]:
        s=(z.max()-p[:,2])/span
        xy=np.column_stack([np.interp(p[:,2],centers,cent[:,i]) for i in range(2)])
        for j,loc in enumerate((.16,.48,.80)):
            w=np.exp(-((s-loc)/.16)**2);q=p.copy();q[:,:2]-=(p[:,:2]-xy)*(.12*w[:,None])
            shape(ob,'Traveling_contraction_'+str(j+1),q,[(1,0.),(3+j*7,0.),(6+j*7,1.),(10+j*7,0.),(25,0.)])
        mark(ob,'continuous renal-to-bladder contraction wave on atlas geometry')
def sphincter(col,k):
    obs=organ_meshes(col)
    if k=='C06':
        lumen=next(o for o in obs if o.name=='Urethral_lumen');sph=next(o for o in obs if o.name=='External_sphincter')
        v=meshpoints(lumen.data);from_curve=v[:-2].reshape(-1,14,3).mean(1)
        s=np.linspace(0,1,64);z=np.linspace(0,1,len(from_curve));path=np.stack([np.interp(s,z,from_curve[:,a]) for a in range(3)],axis=1)
        m=MOUNTS[k]['rest'];mounted=world(path,m);top=np.argmax(mounted[:,2])
        weight=smoothstep((mounted[:,2]-mounted[:,2].max()+.012)/.012)
        mounted+=weight[:,None]*(np.array([-.0001,.0150,.3322])-mounted[top])
        path=inverse(mounted,m)
        lumen['v02_urinary_endpoint_vertices']=list(range(24*int(top),24*(int(top)+1)))
        radius=.00105+.00019*np.sin(s*np.pi);c=path[42]
        rv,rf=torus(c,.00194,.00050,48,14,(1,1,1.70));set_mesh(sph,rv,rf)
        mark(sph,'closed external sphincter around a continuous narrowing channel')
    else:
        v=np.vstack([meshpoints(o.data) for o in obs if o.get('role')=='anatomy']);lo,hi=v.min(0),v.max(0)
        t=np.linspace(0,1,60);c=(lo+hi)*.5
        path=c+np.stack([np.zeros_like(t),.0012*np.sin(np.pi*t),(hi[2]-lo[2])*(.85*t-.425)],axis=1)
        s=t;radius=.0013+.0004*np.cos(2*np.pi*(s-.5))**2
        lumen=representative(col,'Anal_canal_fluid_domain',tube(path,radius,24),'fluid_domain')
    v,f=tube(path,radius,24);set_mesh(lumen,v,f)
    narrow,_=tube(path,radius*(1-.62*np.exp(-((s-.66)/.15)**2)),24)
    shape(lumen,'Partial_sphincter_closure',narrow,FILL);mark(lumen,'patent control lumen with localized sphincter narrowing')
def kidney(key,col):
    for o in organ_meshes(col):
        n=o.name
        if n=='Nephron_proximal_coil':thin_tube(o,.44)
        elif 'outer_cortex' in n or (key=='C01' and 'capsule' in n) or (key=='C02' and 'renal_column' in n):fix_reference(o)
    # Add an editable collecting funnel with a neck registered to the ipsilateral ureter.
    target=port(key,'C03' if key=='C01' else 'C04');hilum=next(o for o in organ_meshes(col) if 'hilum' in o.name)
    origin=meshpoints(hilum.data).mean(0);s=np.linspace(0,1,26)
    if np.linalg.norm(target-origin)<.001:origin=target+np.array([0.,.001,.004])
    path=(1-s[:,None])*origin+s[:,None]*target;rad=.00054+.00083*(1-s)**1.6
    representative(col,'Renal_pelvis_to_ureter',tube(path,rad,24),'collecting_funnel')
def pancreatic_duct(col):
    outer=next(o for o in organ_meshes(col) if o.get('role')=='anatomy')
    lumen=next(o for o in organ_meshes(col) if o.get('role')=='inner_reference')
    ref=outer.copy();ref.data=outer.data.copy();col.objects.link(ref);ref.name='Reference_FJ1896_pancreatic_duct'
    ref['role']='atlas_reference';ref.hide_render=True;ref.hide_viewport=True
    xyz=np.unique(meshpoints(outer.data),axis=0)
    center=xyz.mean(0);axis=np.linalg.svd(xyz-center,full_matrices=False)[2][0]
    if axis[0]<0:axis=-axis
    axial=(xyz-center)@axis;u=np.linspace(axial.min(),axial.max(),140);h=.00065
    weights=np.exp(-.5*((u[:,None]-axial[None,:])/h)**2)
    projected=xyz-center-axial[:,None]*axis
    radial=weights@projected/weights.sum(1)[:,None]
    path=center+u[:,None]*axis+radial
    diam=np.linalg.norm(projected[None,:,:]-radial[:,None,:],axis=2)
    radius=np.clip((weights*diam).sum(1)/weights.sum(1),.00013,.00072)
    from modeling import triangulate_strip
    basis=np.eye(3)[np.argmin(abs(axis))];basis-=axis*(axis@basis);basis/=np.linalg.norm(basis)
    angles=np.linspace(0,2*np.pi,28,endpoint=False)
    ring=np.cos(angles)[:,None]*basis+np.sin(angles)[:,None]*np.cross(axis,basis)
    # Adjacent cross-sections have strictly increasing axial coordinates, even at tight bends.
    shell=path[:,None,:]+radius[:,None,None]*ring
    vv,ff=triangulate_strip(shell,True);set_mesh(outer,vv,ff)
    fluid=path[:,None,:]+.61*radius[:,None,None]*ring
    fluid[0]=.70*fluid[0]+.30*fluid[1];fluid[-1]=.70*fluid[-1]+.30*fluid[-2]
    vv,ff=triangulate_strip(fluid,True);set_mesh(lumen,vv,ff)
    mark(outer,'continuous main duct swept along 140 stations measured on FJ1896; original atlas surface available as a hidden reference')
    mark(lumen,'closed central fluid domain with recessed ends inside the main duct wall')
def gland_duct(col):
    ob=next(o for o in organ_meshes(col) if o.name.startswith('common hepatic duct'));v=meshpoints(ob.data)
    outlet=port('E12','E01');nearest=np.argsort(np.linalg.norm(v-outlet,axis=1))[:8];p=v[nearest].mean(0)
    # Begin where the common hepatic and cystic routes converge; then reach the duodenal port.
    cyst=next(o for o in organ_meshes(col) if o.name.startswith('cystic duct'));cv=meshpoints(cyst.data)
    tree=bvh_local(v,faces(ob.data));d=[tree.find_nearest(x)[3] for x in cv];ij=np.argsort(d)[:min(8,len(d))]
    start=np.array([tree.find_nearest(cv[i])[0][:] for i in ij]).mean(0)
    junction=(start+p)*.5;control=np.array([start,junction,outlet]);time=np.linspace(0,1,34)[:,None]
    path=(1-time)**2*control[0]+2*(1-time)*time*control[1]+time**2*control[2]
    # Preserve the end positions while separating the distal bile and pancreatic routes in sitting.
    m=MOUNTS['E12']['rest'];mounted=world(path,m);u=time.ravel()
    mounted[:,1]+=.001*np.exp(-((u-.83)/.15)**2)*smoothstep((1-u)/.09)
    path=inverse(mounted,m)
    representative(col,'Common_bile_duct_to_duodenum',tube(path,.00049,20),'bile_outflow')
def bvh_local(v,f):
    from geometry_checks import bvh
    return bvh(v,f)
def refine(key,col,cache):
    obs=organ_meshes(col)
    if key in ('C01','C02'):kidney(key,col);return
    if key in ('C03','C04'):ureter(col,key);return
    if key in ('C06','E08'):sphincter(col,key);return
    if key=='E12':gland_duct(col);return
    if key=='E13':pancreatic_duct(col);return
    if key in ('E09','E11','B11'):
        targets={'E09':['triangular_ligament'],'E11':['head_of_pancreas'],'B11':['left portal vein','right portal vein']}[key]
        for ob in obs:
            if key=='B11' and ob.name=='right portal vein_FJ2405':
                surface=np.load(cache/'B11_right.npz');set_mesh(ob,surface['v'],surface['f'])
                mark(ob,'repair of the FJ2405 right portal branch using its original voxelized surface')
            elif any(n in ob.name for n in targets):fix_reference(ob)
            if key=='B11':
                m=MOUNTS[key]['rest'];v=meshpoints(ob.data);w=world(v,m)+np.array([0.,.007,.006])
                set_mesh(ob,inverse(w,m),faces(ob.data))
                ob['v02_registration']='7 mm posterior, 6 mm superior in Q rest coordinates to separate portal and biliary surfaces'
        return
    if key=='E06':
        from colon_fit import fit
        fit(col);return
    if key in ('E02','E03'):
        if key=='E03':
            mat=MOUNTS[key]['rest']
            for ob in obs:
                def shift(p,idx,base):
                    w=world(p,mat)*1000;amt=.006*gate(25,w[:,0],0,11)*gate(22,w[:,2],333.4,10)
                    out=p.copy();out[:,1]-=amt/mat[1][1];return out
                replace_layers(ob,shift)
            mark(obs[0],'local anterior bowel clearance alongside the bladder')
        chosen=next(o for o in obs if o.name.startswith('proximal part'))
        intestine_patch(col,chosen,'Jejunal_villi_sample' if key=='E02' else 'Ileal_mucosal_sample',5 if key=='E02' else 3,'villus');return
    outside=next(o for o in obs if o.get('role')=='anatomy')
    if key=='E05':
        m=MOUNTS[key]['rest'];w=world(meshpoints(outside.data),m)*1000
        weight=smoothstep((-w[:,0]-17)/14)
        w+=weight[:,None]*np.array([5.45,-4.,-2.15])
        set_mesh(outside,inverse(w*.001,m),faces(outside.data));mark(outside,'appendiceal base inserted into the cecum, clear of the ascending colon')
    if key=='E01':
        m=MOUNTS[key]['rest'];v=meshpoints(outside.data);w=world(v,m)*1000
        x,y,z=w.T;upper=smoothstep((z-365)/10)*smoothstep((-x+1.5)/12)
        lower=smoothstep((365-z)/9)*np.exp(-((x+14)/14)**4)
        w[:,1]+=7*upper;w[:,2]+=6*upper+3.5*lower
        set_mesh(outside,inverse(w*.001,m),faces(outside.data));mark(outside,'local duodenal clearance from pancreatic head, gallbladder and ileum')
    if key=='E04':
        m=MOUNTS[key]['rest'];v=meshpoints(outside.data);w=world(v,m)*1000
        anchor=np.array([-29.57,2.18,334.45]);d=np.linalg.norm(w-anchor,axis=1)
        w+=np.exp(-(d/8.5)**2)[:,None]*np.array([-3.6,-1.25,-4.9])
        set_mesh(outside,inverse(w*.001,m),faces(outside.data));mark(outside,'local cecal junction follows the native ascending colon')
    if key in ('C05','D10'):
        v=meshpoints(outside.data);kb=outside.data.shape_keys.key_blocks['Filling_cycle'];peak=shape_points(kb)
        if key=='C05':
            s=(v[:,2]-v[:,2].min())/np.ptp(v[:,2]);weight=.24+.76*smoothstep(s/.56)
            mark(outside,'dome expands while the bladder neck moves less')
        else:
            w=world(v,MOUNTS[key]['rest'])*1000
            weight=1-gate(10,w[:,0],20,4.5)*gate(9,w[:,1],-12,4)*gate(9,w[:,2],397,4)
            weight*=1-gate(18,w[:,0],19,11)*gate(11,w[:,1],-26,5.5)*gate(12,w[:,2],375,6)
            mark(outside,'local reduction of filling near the hepatic capsule and the anterior abdominal wall in the seated pose')
        kb.data.foreach_set('co',np.ascontiguousarray(v+(peak-v)*weight[:,None],dtype='f4').ravel());outside.data.update()
    if key in ('C05','E04'):
        from smooth_surface import soften
        soften(outside)
    outside,inner=paired(col,.00012 if key=='E13' else .00024)
    if key in ('E01','E04','E05'):
        name={'E01':'Duodenal_circular_fold_sample','E04':'Cecal_mucosal_fold_sample','E05':'Appendiceal_lymphoid_sample'}[key]
        intestine_patch(col,outside,name,3,'nodule' if key=='E05' else 'fold')
    if key=='E10':
        # Trace the outlet as a distal neck extension from the nearest wall point to the model interface.
        p=port(key,'E12');v=meshpoints(outside.data);d=np.linalg.norm(v-p,axis=1);a=v[np.argmin(d)];length=np.linalg.norm(a-p)
        if length>.0002:
            s=np.linspace(0,1,16)[:,None];representative(col,'Gallbladder_neck_outlet',tube(a+(p-a)*s,.00035,18),'bile_outflow')
