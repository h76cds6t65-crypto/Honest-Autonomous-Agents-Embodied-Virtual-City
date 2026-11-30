"""Make eight scale-locked orthographic views per subject, indexed PDF and regional inspection sheet."""
from pathlib import Path
import ctypes,io,json,math,sys,subprocess
import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image,ImageDraw,ImageFont
from reportlab import rl_config
rl_config.useA85=0
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P.parent/'v02/src'))
from common import ORDER,load,write
VIEWS=[('正面',(0,-1,0)),('左前 45°',(1,-1,0)),('左側',(1,0,0)),('左後 45°',(1,1,0)),
       ('背面',(0,1,0)),('右後 45°',(-1,1,0)),('右側',(-1,0,0)),('右前 45°',(-1,-1,0))]
REGIONS={'Airway':('氣管與左右主支氣管',['A05','A06','A07']),'Tears':('左淚囊與鼻淚管',['G14','G16']),'Ear':('左右耳咽管',['G18','G19']),'Pelvis':('子宮與雙側附件',['R01','R02','R03','R04','R05','R06'])}
COLORS={'A05':'bd8276','A06':'79a699','A07':'b6a076','G14':'49918c','G16':'75aca4','G18':'c08970','G19':'b4a47d','R01':'e3b175','R02':'e3b175','R03':'cf908d','R04':'cf908d','R05':'b96e80','R06':'d59a91'}
BG=(251,251,246);INK='#173c38';MUTED='#4e6860';FAINT='#d3ded4'
def save_pdf_page(pdf,page,key,title):
    pdf.bookmarkPage(key);pdf.addOutlineEntry(title,key,level=0,closed=False)
    stream=io.BytesIO();page.save(stream,'JPEG',quality=92,optimize=True);stream.seek(0)
    pdf.drawImage(ImageReader(stream),0,0,680,455);pdf.showPage()
def main(cache,output_root=P):
    reg=load(cache/'index.json');assert len(reg)==32
    libfile=cache/'raster.so';subprocess.run(['cc','-O3','-fPIC','-shared',str(P.parent/'v02/src/raster.c'),'-lm','-o',str(libfile)],check=True)
    lib=ctypes.CDLL(str(libfile));arr=lambda t:ndpointer(dtype=t,flags='C_CONTIGUOUS')
    lib.render.argtypes=[ctypes.c_int,ctypes.c_int,arr('f8'),arr('i4'),ctypes.c_int,arr('f8'),arr('uint8'),arr('f4')]
    fonts={}
    def font(s,b=False):
        if (s,b) not in fonts:fonts[s,b]=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=3)
        return fonts[s,b]
    mats=[]
    for label,cam in VIEWS:
        cam=np.array(cam,dtype=float);cam/=np.linalg.norm(cam);rt=np.cross([0.,0.,1.],cam);dn=-np.cross(cam,rt)
        mats.append(np.stack([rt,dn,cam],axis=1))
    def read_parts(code):
        ks=REGIONS[code][1] if code in REGIONS else [code];out=[]
        for k in ks:
            with np.load(cache/(k+'.npz')) as data:
                for row in reg[k]['meshes']:
                    i=str(row['index']);v=data['v'+i].astype(float);f=data['f'+i]
                    if k in COLORS:c=np.frombuffer(bytes.fromhex(COLORS[k]),'u1').astype('f8')
                    else:c=np.clip((np.power(np.maximum(0.,row['rgb']),.44)*.82+.1)*255,52,235)
                    out.append((v,np.ascontiguousarray(f,'i4'),c))
        assert out,code
        return out
    metrics={};thumbdir=cache/'review';thumbdir.mkdir(exist_ok=True);topviews={}
    def page_for(code,num):
        parts=read_parts(code);w,h=310,268;ww,hh=w*2,h*2
        vertices=np.vstack([v for v,_,_ in parts]);center=(vertices.max(0)+vertices.min(0))/2
        centered=[((v-center),f,c) for v,f,c in parts]
        width=max(np.max(np.abs((vertices-center)@m[:,0])) for m in mats)*2
        height=np.ptp(vertices[:,2]);scale=min(.86*ww/max(width,1e-7),.86*hh/max(height,1e-7))
        name=REGIONS[code][0] if code in REGIONS else reg[code]['name']
        header='系統裝配' if code in REGIONS else code
        page=Image.new('RGB',(1360,910),BG);dr=ImageDraw.Draw(page);thumbs=[]
        dr.text((39,26),'自成之境    /    Q 型龍娘 v49    /    器官模型 v04',font=font(22,1),fill='#567f70',anchor='lt')
        dr.text((36,72),name,font=font(46,1),fill=INK,anchor='lt');dr.text((1318,85),header,font=font(25,1),fill=MUTED,anchor='rt')
        dr.line((39,134,1320,134),fill=FAINT,width=2);metrics[code]={}
        for j,((label,_),m) in enumerate(zip(VIEWS,mats)):
            x=38+(j%4)*324;y=154+(j//4)*321
            pixels=np.full((hh,ww,3),BG,'u1');depth=np.full((hh,ww),-np.inf,'f4')
            for v,f,c in centered:
                proj=(v@m)*scale+[ww/2,hh/2,0]
                lib.render(ww,hh,np.ascontiguousarray(proj),f,len(f),c,pixels,depth)
            mask=np.isfinite(depth);ys,xs=np.nonzero(mask)
            assert len(xs)>0 and 0<xs.min()<=xs.max()<ww-1 and 0<ys.min()<=ys.max()<hh-1,(code,label)
            metrics[code][label]={'visible_pixels':int(len(xs)),'pixel_margins':[int(xs.min()),int(ww-1-xs.max()),int(ys.min()),int(hh-1-ys.max())],
                                  'pixels_per_millimetre':float(scale/2)}
            img=Image.fromarray(pixels).resize((w,h),Image.Resampling.LANCZOS);page.paste(img,(x,y+34));thumbs.append(img)
            dr.text((x+10,y+3),label,font=font(21,1),fill=INK,anchor='lt');dr.line((x+9,y+296,x+303,y+296),fill=FAINT)
        raw=85/(scale/2);expo=10**math.floor(math.log10(raw));bar=max(k*expo for k in [.1,.2,.5,1,2,5,10] if k*expo<=raw)
        px=bar*scale/2
        dr.line((43,842,43+px,842),fill=INK,width=3);dr.line((43,836,43,849),fill=INK,width=2);dr.line((43+px,836,43+px,849),fill=INK,width=2)
        dr.text((52+px,830),('%g mm'%bar),font=font(18),fill=MUTED,anchor='lt')
        note='八個視角共用同一倍率，左右依角色自身。'
        if code=='Pelvis':note+=' 子宮前壁、後壁和宮底連續包覆。'

        dr.text((290,830),note,font=font(19),fill=MUTED,anchor='lt');dr.text((1320,830),'%02d / 36'%num,font=font(19,1),fill=MUTED,anchor='rt')
        page.resize((680,455),Image.Resampling.LANCZOS).save(thumbdir/(code+'.jpg'),quality=89)
        if code in REGIONS:topviews[code]=thumbs
        return name,page
    order=[*REGIONS,*sorted(reg)]
    assert len(order)==36
    pdf=canvas.Canvas(str(output_root/'views/Organ_Multiview_v04.pdf'),pagesize=(680,455),pageCompression=1)
    pdf.setTitle('自成之境｜Q 型龍娘 v49 器官八視角圖錄');pdf.setAuthor('自成之境')
    for i,code in enumerate(order,1):
        title,page=page_for(code,i);save_pdf_page(pdf,page,code,title if code in REGIONS else code+' '+title)
    pdf.save();write(output_root/'qa/multiview_coverage.json',dict(count=len(order),angles=[v[0] for v in VIEWS],subjects=metrics))
    overview=Image.new('RGB',(1540,1214),BG);d=ImageDraw.Draw(overview)
    d.text((43,29),'自成之境   /   Q 型龍娘 v49',font=font(21,1),fill='#507d69',anchor='lt')
    d.text((40,73),'器官接口的背面與側面',font=font(49,1),fill=INK,anchor='lt')
    d.text((1490,93),'站姿 · 第 1 格',font=font(23),fill=MUTED,anchor='rt');d.line((42,140,1495,140),fill=FAINT,width=2)
    indices=[1,2,3,4]
    for j,i in enumerate(indices):d.text((363+j*319,166),VIEWS[i][0],font=font(24,1),fill=INK,anchor='mt')
    for r,code in enumerate(REGIONS):
        y=213+r*228;d.text((44,y+95),REGIONS[code][0],font=font(23,1),fill=INK,anchor='lt')
        for j,i in enumerate(indices):
            tile=topviews[code][i].resize((244,211),Image.Resampling.LANCZOS);overview.paste(tile,(239+j*319,y))
        d.line((42,y+219,1496,y+219),fill=FAINT)
    d.text((44,1162),'左右依角色自身。每列採相同倍率。完整圖錄另收正面、右側與右斜角，包含 32 件單體與 4 組裝配。',font=font(21),fill=MUTED,anchor='lt')
    overview.save(output_root/'views/Organ_Overview_v04.png',optimize=True)
if __name__=='__main__':main(Path(sys.argv[-1]))
