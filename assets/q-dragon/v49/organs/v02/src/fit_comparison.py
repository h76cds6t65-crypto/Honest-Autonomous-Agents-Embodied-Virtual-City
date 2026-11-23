"""Three matched views of the legacy and revised meshes at identical positions and scale."""
from pathlib import Path
import sys
import numpy as np
P=Path(__file__).resolve().parents[1]
CASES=[('泌尿道的兩側入口','斜後方',('C03','C04','C05','C06'),(.25,1,.08)),
       ('膀胱的側面輪廓','左前 45°',('C05',),(1,-1,0)),
       ('胃與十二指腸的銜接','右前 45°',('D10','E01'),(-1,-1,.09))]
def extract(dest):
    import bpy
    sys.path.insert(0,str(P/'src'))
    from common import BASE,SPEC,model,MOUNTS,world,evaluated,faces
    out={}
    color={'C03':[188,149,80],'C04':[188,149,80],'C05':[187,125,101],'C06':[153,113,64],'D10':[200,132,125],'E01':[214,167,114]}
    for ver in (1,2):
        for k in {k for _,_,ks,_ in CASES for k in ks}:
            src=BASE/'models'/SPEC[k]['file'] if ver==1 else model(k)
            bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False);sc=bpy.context.scene;sc.frame_set(1)
            obs=[o for o in sc.objects if o.type=='MESH' and (o.get('role') in ('anatomy','junction_wall') or (k=='C06' and o.name=='Urethral_lumen'))]
            if k=='D10':obs=[o for o in obs if o.get('role') in ('anatomy','junction_wall')]
            for i,o in enumerate(obs):
                tag=f'{ver}_{k}_{i}'
                out[tag+'v']=world(evaluated(o),MOUNTS[k]['rest'])*1000;out[tag+'f']=faces(o.data)
                out[tag+'c']=np.array([199,146,67] if o.get('role')=='junction_wall' else color[k],'f8')
    np.savez(dest,**out)
def render(archive,out):
    from PIL import Image,ImageDraw,ImageFont
    import ctypes,subprocess
    from numpy.ctypeslib import ndpointer
    libfile=archive.parent/'raster.so';subprocess.run(['cc','-O3','-fPIC','-shared',str(P/'src/raster.c'),'-lm','-o',str(libfile)],check=True)
    lib=ctypes.CDLL(str(libfile));arr=lambda t:ndpointer(dtype=t,flags='C_CONTIGUOUS')
    lib.render.argtypes=[ctypes.c_int,ctypes.c_int,arr('f8'),arr('i4'),ctypes.c_int,arr('f8'),arr('uint8'),arr('f4')]
    def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=3)
    d=np.load(archive);bg=(251,251,246);image=Image.new('RGB',(1390,1052),bg);draw=ImageDraw.Draw(image);ink='#173c38'
    draw.text((43,25),'自成之境   /   Q 型龍娘 v49',font=font(23,1),fill='#537d6b',anchor='lt');draw.text((40,68),'裝配修正前後',font=font(47,1),fill=ink,anchor='lt')
    for x,t in ((588,'原模型 v01'),(1100,'修正後 v02')):draw.text((x,151),t,font=font(26,1),fill=ink,anchor='mt')
    for j,(title,view,ks,cam) in enumerate(CASES):
        y=191+j*270
        draw.line((40,y,1350,y),fill='#d0ded4',width=2);draw.text((42,y+101),title,font=font(25,1),fill=ink,anchor='lt');draw.text((43,y+145),view,font=font(19),fill='#5a746c',anchor='lt')
        cam=np.array(cam,float);cam/=np.linalg.norm(cam);r=np.cross([0.,0.,1.],cam);r/=np.linalg.norm(r);m=np.stack([r,-np.cross(cam,r),cam],axis=1)
        buckets=[]
        for ver in (1,2):
            items=[]
            for key in ks:
                for name in sorted([n[:-1] for n in d.files if n.startswith(f'{ver}_{key}_') and n.endswith('v')]):
                    items.append((d[name+'v']@m,d[name+'f'],d[name+'c']))
            buckets.append(items)
        lo=np.min([v.min(0) for items in buckets for v,_,_ in items],0);hi=np.max([v.max(0) for items in buckets for v,_,_ in items],0)
        size=(470,248);w,h=size[0]*2,size[1]*2;scale=min(.90*w/(hi[0]-lo[0]),.90*h/(hi[1]-lo[1]));mid=(hi+lo)*.5
        for i,items in enumerate(buckets):
            rgba=np.full((h,w,3),bg,'u1');depth=np.full((h,w),-np.inf,'f4')
            for v,f,c in items:lib.render(w,h,np.ascontiguousarray((v-mid)*scale+[w/2,h/2,0]),np.ascontiguousarray(f,'i4'),len(f),c,rgba,depth)
            image.paste(Image.fromarray(rgba).resize(size,Image.Resampling.LANCZOS),(350+i*508,y+12))
    draw.text((43,1009),'每一列的相機、裝配座標與倍率一致。金褐色短管為新增的胃腸銜接段。',font=font(20),fill='#536d63',anchor='lt')
    image.save(out,optimize=True)
if __name__=='__main__':
    if '--' in sys.argv:extract(Path(sys.argv[-1]))
    else:render(Path(sys.argv[1]),Path(sys.argv[2]))
