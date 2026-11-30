"""Eight registered views each of six whole tissues and six internal or local views from actual Blender triangles."""
import sys,json,ctypes,subprocess,io,math
from pathlib import Path
import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image,ImageDraw,ImageFont
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
rl_config.useA85=0
V=Path(__file__).resolve().parents[1]
rows={'B10':('組織微血管床','七條交換支路連接小動脈與小靜脈，橙色肌環位於各支路入口。','從斜上方局部剖視血管壁，檢查七條交換支路。'),
'G09':('汗腺','三條肌上皮帶沿盤曲分泌部延伸，導管通到皮膚上的汗孔。','局部剖視管壁，顯示深部盲端與盤曲分泌部。'),
'H03':('淋巴結','包膜有凹入的門部，並留有三個輸入及一個輸出開口。','移開包膜與前排濾泡，顯示淋巴竇、髓索與生發中心。'),
'H05':('紅骨髓','周邊骨小梁相互連通，內含血竇、造血組織及脂肪單元。','移開骨小梁，放大中央 20 mm 的骨髓組織與竇道。'),
'H07':('肌束與肌腱','肌外膜包住七個肌束，兩端與肌腱相接。','取肌腹中央 8 mm，依肌束著色。七組各含五條代表性肌纖維。'),
'H08':('肋間肌','每側十一個肋間隙依角色的肋骨定位。圖中淺灰為角色肋骨。','放大左側第四至第六肋間隙。磚紅為外層、赭色為內層、紫色為最內層。')}
angles=['正面','左前 45°','左側','左後 45°','背面','右後 45°','右側','右前 45°'];bg=(249,248,242);ink='#233f40';sub='#52706a';rule='#c7d4cb'
def label(d,xy,txt,n,b=False,color=ink,anchor='lt'):
    folder='/usr/share/fonts/opentype/noto/NotoSansCJK-';d.text(xy,txt,font=ImageFont.truetype(folder+('Bold' if b else 'Regular')+'.ttc',n,index=3),fill=color,anchor=anchor)
def camera(az,el):
    a,b=np.radians([az,el]);cam=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)]);rt=np.array([np.cos(a),np.sin(a),0]);return np.stack([rt,-np.cross(cam,rt),cam],axis=1)
def parts(cache,k,inner):
    rr=json.loads((cache/('preview_'+k+'.json')).read_text());ps=[]
    with np.load(cache/('preview_'+k+'.npz')) as a:
        for rec in rr:
            i=str(rec['index']);name=rec['name'];layer=rec['layer'];v=a['v'+i];f=a['f'+i];col=np.clip(np.power(rec['rgb'],.56)*241,30,245)
            if inner:
                if k in ['H03','H05','H07'] and layer=='cover':continue
                if k=='H03' and name.startswith('Follicle_') and name.endswith('A'):continue
                if k=='H07' and layer=='detail':continue
                if k in ['H05','H07']:
                    z=v[f].mean(1)[:,2];f=f[abs(z)<(10 if k=='H05' else 4)]
                    if not len(f):continue
                if k=='H08' and not any(t in name for t in ['_L04_','_L05_','_L06_']):continue
                if (k=='B10' and 'wall' in name) or (k=='G09' and 'pore' in name):
                    z=v[f].mean(1)[:,2];f=f[z<np.quantile(z,.60)]
                if k=='H07' and name.startswith('Muscle_fibres_'):col=np.array([(187,87,75),(184,134,60),(98,145,118),(82,138,151),(117,115,157),(165,105,137),(177,140,114)][int(name.rsplit('_',1)[1])-1],float)
            used,ix=np.unique(f,return_inverse=True);ps.append((v[used],np.ascontiguousarray(ix.reshape(f.shape),'i4'),np.ascontiguousarray(col,'f8')))
    if k=='H08' and not inner:
        with np.load(cache/'ribs.npz') as a:
            for n in a.files:
                if not n.startswith('f'):ps.append((a[n],np.ascontiguousarray(a['f'+n],'i4'),np.array([201.,199.,183.])))
    return ps
def main(cache):
    so=cache/'render.so';subprocess.run(['cc','-O3','-shared','-fPIC',str(V.parent/'v02/src/raster.c'),'-lm','-o',str(so)],check=True)
    lib=ctypes.CDLL(str(so));arr=lambda t:ndpointer(dtype=t,flags='C_CONTIGUOUS');lib.render.argtypes=[ctypes.c_int,ctypes.c_int,arr('f8'),arr('i4'),ctypes.c_int,arr('f8'),arr('uint8'),arr('f4')]
    def draw(mesh,mats,w,h):
        allv=np.vstack([v for v,f,c in mesh]);mid=(allv.max(0)+allv.min(0))/2;vv=allv-mid
        scale=min(.43*w/max(1e-8,max(abs(vv@m[:,0]).max() for m in mats)),.43*h/max(1e-8,max(abs(vv@m[:,1]).max() for m in mats)));ims=[];metrics=[]
        for m in mats:
            buf=np.full((h,w,3),bg,'u1');z=np.full((h,w),-np.inf,'f4')
            for v,f,c in mesh:lib.render(w,h,np.ascontiguousarray((v-mid)@m*scale+[w/2,h/2,0]),f,len(f),c,buf,z)
            y,x=np.where(np.isfinite(z));margins=[int(x.min()),int(w-1-x.max()),int(y.min()),int(h-1-y.max())];assert min(margins)>1;ims.append(Image.fromarray(buf));metrics.append(dict(pixels=len(x),margins=margins))
        return ims,metrics,scale
    pdf=canvas.Canvas(str(V/'views/Tissue_Multiview_v05.pdf'),pagesize=(740,470),pageCompression=1);pdf.setTitle('自成之境｜六件器官的八視角與分層檢查');pdf.setAuthor('自成之境');stats={};thumbs={};proof=[]
    for n,(k,(title,outer,inside)) in enumerate(rows.items()):
        for detail in [False,True]:
            el=(44 if k=='B10' else (52 if k=='H07' else 13)) if detail else 0;ps=parts(cache,k,detail)
            imgs,metrics,scale=draw(ps,[camera(i*45,el) for i in range(8)],624,474);stats[k+'_'+str(int(detail))]=dict(elevation_deg=el,yaw_deg=list(range(0,360,45)),pixels_per_mm=scale,views=metrics)
            page=Image.new('RGB',(1480,940),bg);d=ImageDraw.Draw(page);label(d,(44,31),'自成之境   /   Q 型龍娘 v49   /   器官 v05',23,True,sub);label(d,(41,78),title,57,True);mode='分層與局部' if detail else '完整外形';label(d,(1437,96),k+'    '+mode,26,True,sub,'rt');d.line((44,162,1436,162),fill=rule,width=2);label(d,(46,183),inside if detail else outer,24,color=sub)
            for j,im in enumerate(imgs):
                x=47+j%4*351;y=245+j//4*290;label(d,(x+6,y),angles[j],21,True);page.paste(im.resize((312,237),Image.Resampling.LANCZOS),(x+8,y+30));d.line((x+5,y+270,x+332,y+270),fill=rule)
            px=scale/2;bar=max(b*10**a for b in [1,2,5] for a in range(-4,5) if b*10**a*px<112);d.line((48,876,48+px*bar,876),fill=ink,width=3);label(d,(62+px*bar,863),'%g mm'%bar,20)
            label(d,(360,863),'八圖共用同一倍率。'+('相機高於水平面 %d°。'%el if detail else '正交視圖，左右依角色自身。'),19,color=sub);label(d,(1436,863),'%02d / 12'%(2*n+int(detail)+1),19,True,sub,'rt')
            stream=io.BytesIO();page.save(stream,'JPEG',quality=92,optimize=True);stream.seek(0);pdf.bookmarkPage(k+str(detail));pdf.addOutlineEntry(title+'｜'+mode,k+str(detail));pdf.drawImage(ImageReader(stream),0,0,740,470);pdf.showPage();proof.append(page.resize((370,235),Image.Resampling.LANCZOS))
            hero,_,_=draw(ps,[camera(53 if k=='H08' else 25,{'B10':56,'G09':15,'H03':12,'H05':22,'H07':28,'H08':14}[k])],572,335);thumbs[k,detail]=hero[0]
    pdf.save();(V/'qa/multiview.json').write_text(json.dumps(stats,indent=1));review=Image.new('RGB',(1110,940),bg)
    for i,im in enumerate(proof):review.paste(im,(i%3*370,i//3*235))
    review.save(cache/'review.png')
    sheet=Image.new('RGB',(1560,1270),bg);d=ImageDraw.Draw(sheet);label(d,(42,31),'自成之境  /  Q 型龍娘 v49',23,True,sub);label(d,(40,79),'六件器官與組織的實際網格',55,True);label(d,(1514,104),'v05',29,True,sub,'rt');d.line((43,161,1516,161),fill=rule,width=2)
    notes=['七條交換支路與入口肌環','盤曲腺體、導管與單一汗孔','淋巴竇、濾泡與髓索','骨小梁內的血竇與造血組織','七束、共 35 條代表性肌纖維','雙側肋間肌與角色的肋骨']
    for j,k in enumerate(rows):
        x=42+j%3*494;y=191+j//3*494;label(d,(x+4,y),k,20,True,sub);label(d,(x+60,y-4),rows[k][0],34,True);sheet.paste(thumbs[k,k in ['H07','H03']].resize((468,274),Image.Resampling.LANCZOS),(x,y+69));label(d,(x+4,y+374),notes[j],22,color=sub);d.line((x+4,y+429,x+468,y+429),fill=rule)
    label(d,(47,1187),'各格獨立取景。淋巴結與肌束移開外層，肌纖維依分束著色。完整圖錄每件附八視角與比例尺。',23,color=sub);sheet.save(V/'views/Tissue_Overview_v05.png',optimize=True)
if __name__=='__main__':main(Path(sys.argv[-1]))
