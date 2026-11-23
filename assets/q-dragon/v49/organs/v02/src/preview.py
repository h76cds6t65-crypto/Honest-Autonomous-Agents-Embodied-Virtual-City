"""Orthographic documentation preview made from the saved 3D meshes in their mounted positions."""
from pathlib import Path
import sys,json
import numpy as np
P=Path(__file__).resolve().parents[1]
def extract(cache):
    import bpy
    sys.path.insert(0,str(P/'src'))
    from common import evaluated,faces,world
    from fit_check import selected
    bpy.ops.wm.open_mainfile(filepath=str(P/'systems'/'Q_Organ_Systems_v02.blend'),load_ui=False)
    sc=bpy.context.scene;sc.frame_set(1)
    for lc in bpy.context.view_layer.layer_collection.children:
        for child in lc.children:child.exclude=False
    mounts={o['organ_id']:o for o in sc.objects if 'organ_id' in o}
    rows=[];data={}
    for k in ['A01','A02','A03','A09','A10','C01','C02','C03','C04','C05','C06','D10',*['E%02d'%i for i in range(1,14)],'B11']:
        mount=mounts[k]
        for ob in mount.instance_collection.all_objects:
            if ob.type!='MESH' or ob.hide_render:continue
            n,role=ob.name,ob.get('role')
            if k in ('A01','A02','A03') and not selected(k,ob,''):continue
            if k in ('C01','C02','E09') and 'capsule' not in n:continue
            if k not in ('A09','A10','C06','E08') and (role not in ('anatomy','bile_outflow','junction_wall')):continue
            if k=='E08' and n!='Anal_canal_fluid_domain':continue
            i=str(len(rows));data['v'+i]=world(evaluated(ob),np.array(mount.matrix_world));data['f'+i]=faces(ob.data);rows.append((k,n,i))
    cache.mkdir(exist_ok=True,parents=True);np.savez(cache/'renders.npz',**data);(cache/'render-list.json').write_text(json.dumps(rows))
def layout(cache,out):
    import ctypes,subprocess
    from PIL import Image,ImageDraw,ImageFont
    from numpy.ctypeslib import ndpointer
    libfile=cache/'raster.so';subprocess.run(['cc','-O3','-fPIC','-shared',str(P/'src/raster.c'),'-lm','-o',str(libfile)],check=True)
    lib=ctypes.CDLL(str(libfile));arr=lambda t:ndpointer(dtype=t,flags='C_CONTIGUOUS')
    lib.render.argtypes=[ctypes.c_int,ctypes.c_int,arr('f8'),arr('i4'),ctypes.c_int,arr('f8'),arr('uint8'),arr('f4')]
    data=np.load(cache/'renders.npz');rows=json.loads((cache/'render-list.json').read_text())
    bg=(249,248,243);paper=(255,254,250);ink='#153b38';muted='#516761'
    def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=3)
    def rgb(h):return tuple(bytes.fromhex(h[1:]))
    C={'A01':'#be6270','A02':'#7ba7a5','A03':'#7ba7a5','A09':'#5a8f96','A10':'#5a8f96',
       'C01':'#ac5c52','C02':'#ac5c52','C03':'#d0a24f','C04':'#d0a24f','C05':'#c18864','C06':'#967047',
       'D10':'#d18076','E01':'#ddac76','E02':'#e7b687','E03':'#dca87e','E04':'#b58a77','E05':'#af7964',
       'E06':'#a97766','E07':'#9b695e','E08':'#a57767','E09':'#b16354','E10':'#79a679','E11':'#d5a453','E12':'#548c72','E13':'#8d6634','B11':'#7399af'}
    panels=[
      ('胸膜與心肺','胸腔 · 前視',['A01','A02','A03','A09','A10'],(.10,-1,.08),
       [('臟層胸膜','#7ac1bb'),('壁層胸膜','#5a8f96'),('心臟','#be6270')],'兩側胸膜局部剖開，露出內層與肺。'),
      ('泌尿系統','泌尿道 · 前視',['C01','C02','C03','C04','C05','C06'],(.13,-1,.04),
       [('左右腎臟','#ac5c52'),('左右輸尿管','#d0a24f'),('膀胱與尿道','#c18864')],'兩側尿路皆保留各自的腎臟與輸尿管。'),
      ('胃與各段腸道','消化道 · 斜前視',['D10','E01','E02','E03','E04','E05','E06','E07','E08'],(.24,-1,.21),
       [('胃','#d18076'),('小腸','#e7b687'),('大腸與末端','#a97766')],'結腸可按升、橫、降和乙狀四段單獨開啟。'),
      ('肝膽胰與管路','上腹部 · 斜前視',['E09','E10','E11','E12','E13','B11'],(.34,-1,.13),
       [('肝與門靜脈','#b16354'),('膽囊與膽道','#79a679'),('胰臟與胰管','#d5a453')],'局部剖開肝被膜，以便查看膽道與門靜脈。')]
    def picture(keys,cam):
        scale2=2;w,h=448*scale2,302*scale2
        cam=np.asarray(cam,float);cam/=np.linalg.norm(cam);right=np.cross([0.,0.,1.],cam);right/=np.linalg.norm(right);down=-np.cross(cam,right);mat=np.stack([right,down,cam],axis=1);parts=[]
        for k,n,i in rows:
            if k not in keys:continue
            v,f=data['v'+i],data['f'+i];col=C[k]
            if k in ('A09','A10'):
                col='#7ac1bb' if 'Visceral' in n else '#5a8f96';y=v[f,1].mean(1);z=v[f,2].mean(1)
                if 'Visceral' in n:f=f[(y>np.percentile(y,19))|(z>np.percentile(z,60))]
                else:f=f[(y>np.percentile(y,54))|(z>np.percentile(z,90))]
            if k=='E09':
                t=v[f].mean(1);f=f[(t[:,1]>np.percentile(t[:,1],61))|(t[:,2]>np.percentile(t[:,2],78))]
            parts.append((v@mat,f,np.array(rgb(col),'f8')))
        lo=np.min([v.min(0) for v,_,_ in parts],0);hi=np.max([v.max(0) for v,_,_ in parts],0);s=min(.87*w/(hi[0]-lo[0]),.93*h/(hi[1]-lo[1]));mid=(lo+hi)*.5
        im=np.full((h,w,3),paper,'uint8');d=np.full((h,w),-np.inf,'f4')
        for v,f,c in parts:lib.render(w,h,np.ascontiguousarray((v-mid)*s+[w/2,h/2,0]),np.ascontiguousarray(f,'i4'),len(f),c,im,d)
        return Image.fromarray(im).resize((w//scale2,h//scale2),Image.Resampling.LANCZOS)
    outim=Image.new('RGB',(1540,1076),bg);draw=ImageDraw.Draw(outim)
    draw.text((54,32),'自成之境   /   Q 型龍娘 v49',font=font(23,True),fill='#43786a',anchor='lt')
    draw.text((50,79),'器官裝配預覽',font=font(55,True),fill=ink,anchor='lt')
    draw.text((1490,115),'器官模型 v02   /   站姿 · 第 1 格',font=font(24),fill=muted,anchor='rt')
    draw.line((52,154,1488,154),fill='#b9cac1',width=2)
    for j,(title,tag,keys,cam,legend,note) in enumerate(panels):
        x=48+730*(j%2);y=176+425*(j//2)
        draw.rounded_rectangle((x,y,x+711,y+400),18,fill=paper,outline='#d3ddd3',width=2)
        draw.text((x+22,y+20),title,font=font(30,True),fill=ink,anchor='lt')
        draw.text((x+686,y+28),tag,font=font(17),fill=muted,anchor='rt')
        outim.paste(picture(keys,cam),(x+10,y+61))
        for i,(label,col) in enumerate(legend):
            yy=y+119+i*48;draw.ellipse((x+473,yy+5,x+486,yy+18),fill=col)
            draw.text((x+501,yy),label,font=font(21),fill=ink,anchor='lt')
        draw.line((x+22,y+353,x+688,y+353),fill='#d7e1d9')
        draw.text((x+23,y+368),note,font=font(18),fill=muted,anchor='lt')
    draw.text((53,1033),'依實際 Blender 網格投影，各圖獨立縮放。顏色用於區分部件。',font=font(19),fill=muted,anchor='lt')
    outim.save(out,optimize=True)
if __name__=='__main__':
    if '--' in sys.argv:extract(Path(sys.argv[-1]))
    else:layout(Path(sys.argv[1]),Path(sys.argv[2]))
