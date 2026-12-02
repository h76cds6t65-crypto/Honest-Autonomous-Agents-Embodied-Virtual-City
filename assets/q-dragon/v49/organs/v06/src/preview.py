"""Orthographic projections and planar sections of the measured meshes; colors show organ identity or displacement."""
from pathlib import Path
import ctypes,json,sys,subprocess
from functools import lru_cache
import numpy as np
from numpy.ctypeslib import ndpointer
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_erosion
ROOT=Path(__file__).resolve().parents[1];PAPER=(248,248,243);INK='#203d42';MUTED='#49676a'
PAL={'F01':(177,148,184),'A01':(200,81,82),'A02':(229,159,151),'A03':(229,159,151),'E09':(158,89,77),
     'D10':(232,168,110),'C01':(160,99,143),'C02':(160,99,143),'C05':(211,181,113),'R05':(210,130,150)}
@lru_cache(maxsize=None)
def font(sz,bold):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',sz,index=3)
def label(d,x,y,s,sz=22,b=False,col=INK,anchor='lt'):
    d.text((x,y),s,fill=col,font=font(sz,b),anchor=anchor)
def camera(az,el):
    a,b=np.radians([az,el]);z=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)])
    x=np.array([np.cos(a),np.sin(a),0.]);return np.stack([x,-np.cross(z,x),z],axis=1)
def framing(v,cam,w,h,margin=.93):
    p=v@cam;a=p.min(0);b=p.max(0);return (a+b)*.5,margin*min(w/(b[0]-a[0]),h/(b[1]-a[1]))
def painter(cache):
    so=cache/'raster.so';subprocess.run(['cc','-O3','-shared','-fPIC',str(ROOT.parent/'v02/src/raster.c'),'-lm','-o',str(so)],check=True)
    lib=ctypes.CDLL(str(so));arr=lambda t:ndpointer(dtype=t,flags='C_CONTIGUOUS')
    lib.render.argtypes=[ctypes.c_int,ctypes.c_int,arr('f8'),arr('i4'),ctypes.c_int,arr('f8'),arr('uint8'),arr('f4')]
    def draw(parts,cam,center,scale,w,h):
        canvas=np.full((h,w,3),PAPER,'u1');depth=np.full((h,w),-np.inf,'f4')
        for v,f,col in parts:
            if len(f):
                pts=np.ascontiguousarray((v@cam-center)*scale+[w/2,h/2,0],dtype='f8')
                lib.render(w,h,pts,np.ascontiguousarray(f,'i4'),len(f),np.ascontiguousarray(col,'f8'),canvas,depth)
        return canvas,np.isfinite(depth)
    return draw
def overview(cache):
    draw=painter(cache);im=Image.new('RGB',(1740,930),PAPER);d=ImageDraw.Draw(im)
    label(d,44,32,'自成之境  /  Q 型龍娘 v49',23,True,MUTED)
    label(d,43,78,'跟著骨架彎曲的內皮',53,True)
    label(d,46,158,'淡青色是內層碰撞面。選取十件器官疊加顯示，方便從不同角度檢查位置。',23,False,MUTED)
    cases=[('stand','站立','正面',0,3),('forward','前彎','側前方',45,5),('sit','坐姿','側面',90,7),('squat','下蹲','側後方',136,9),('arms_up','手臂轉動','背面',180,4)]
    for i,(key,pose,view,az,el) in enumerate(cases):
        with np.load(cache/'poses'/(key+'.npz')) as a:
            cam=camera(az,el);w,h=324,479;center,sc=framing(a['inner'],cam,w,h)
            sh,mask=draw([(a['inner'],a['fi'],(148,198,195))],cam,center,sc,w,h)
            organs,sel=draw([(a['v'+k],a['f'+k],c) for k,c in PAL.items()],cam,center,sc,w,h)
            pic=sh*.60+np.array(PAPER)*.40;pic[sel]=.90*organs[sel]+.10*pic[sel]
            border=mask&~binary_erosion(mask);pic[border]=pic[border]*.5+np.array((89,149,148))*.5
            x=28+i*344;im.paste(Image.fromarray(pic.astype('u1')),(x,224))
            label(d,x+w/2,724,pose,29,True,anchor='mt');label(d,x+w/2,769,view,20,False,MUTED,'mt')
    d.line((45,827,1693,827),fill='#bdceca',width=2)
    for i,(n,k) in enumerate([('腦','F01'),('心臟','A01'),('雙肺','A02'),('肝臟','E09'),('胃','D10'),('雙腎','C01'),('子宮','R05'),('膀胱','C05')]):
        x=47+i*205;d.ellipse([x,858,x+17,875],fill=PAL[k]);label(d,x+28,850,n,22)
    im.save(ROOT/'views/Skin_poses_v06.png',optimize=True)
def section(v,f,z):
    t=v[f];signed=t[:,:,2]-z;ok=(signed.min(1)<0)&(signed.max(1)>0);t=t[ok];signed=signed[ok]
    pairs=[];points=[]
    for i,j in [(0,1),(1,2),(2,0)]:
        ok=signed[:,i]*signed[:,j]<0;idx=np.flatnonzero(ok);u=signed[ok,i]/(signed[ok,i]-signed[ok,j])
        pairs.extend(idx);points.extend(t[ok,i]+u[:,None]*(t[ok,j]-t[ok,i]))
    if not len(pairs):return np.empty((0,2,3))
    if not np.all(np.unique(pairs,return_counts=True)[1]==2):return section(v,f,z+2e-8)
    return np.asarray(points)[np.argsort(pairs,kind='stable')].reshape(-1,2,3)
def chest_loop(segments):
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    pts=segments.reshape(-1,3)
    pairs=np.vstack([np.arange(len(pts)).reshape(-1,2),cKDTree(pts).query_pairs(1e-6,output_type='ndarray')])
    graph=coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(pts),len(pts)))
    count,ids=connected_components(graph,directed=False)
    central=[i for i in range(count) if pts[ids==i,0].min()<0<pts[ids==i,0].max()]
    assert len(central)==1
    return segments[ids[::2]==central[0]]
def detail(cache):
    draw=painter(cache);im=Image.new('RGB',(1740,1020),PAPER);d=ImageDraw.Draw(im)
    label(d,44,32,'自成之境  /  Q 型龍娘 v49',23,True,MUTED)
    label(d,43,78,'內皮間距與器官回彈',53,True)
    label(d,46,157,'左側截取站姿胸部。右側是實際施壓、持壓、卸載後的器官網格與逐格量測。',23,False,MUTED)
    d.line([854,233,854,965],fill='#c3d2cc',width=2)
    label(d,46,226,'胸部橫切面',29,True);label(d,46,280,'灰色為外側包絡面，青綠色為內皮。',21,False,MUTED)
    with np.load(cache/'poses/stand.npz') as a:
        for v,f,c,lw in [('outer','fo','#51686a',5),('inner','fi','#15857c',4),('vA02','fA02','#d99c94',1),('vA03','fA03','#d99c94',1),('vA01','fA01','#b55b61',1)]:
            lines=section(a[v],a[f],.451237)
            if v in ('inner','outer'):lines=chest_loop(lines)
            for l in lines:
                xy=l[:,:2]*4400+[432,577];d.line([tuple(p) for p in xy],fill=c,width=lw)
    label(d,431,322,'前',17,False,MUTED,'mt');label(d,431,806,'後',17,False,MUTED,'mt')
    d.line([57,910,145,910],fill=INK,width=4);label(d,101,925,'20 mm',17,False,MUTED,'mt')
    label(d,209,897,'雙線採相同尺度，目標間距 2 mm。',21)
    label(d,900,226,'左腎局部變形',29,True);label(d,900,280,'同一視角與尺度。暖色標出位移較大的表面。',21,False,MUTED)
    traces={k:json.loads((cache/'pressure'/(k+'.json')).read_text()) for k in ('A01','C01','E09')}
    cam=camera(170,5)
    with np.load(cache/'pressure/C01_1.npz') as a:center,sc=framing(a['v'],cam,180,185,.91)
    stops=np.array([(95,150,148),(237,191,121),(205,85,70),(145,49,61)])
    for i,(fr,title) in enumerate([(1,'未受壓'),(10,'持續受壓'),(12,'剛放開'),(40,'恢復末格')]):
        with np.load(cache/'pressure'/f'C01_{fr}.npz') as a:
            v,f=a['v'],a['f'];dist=np.linalg.norm(v-a['raw'],axis=1)[f].mean(1)*1000
            bins=np.clip((dist/4*12).astype(int),0,11);parts=[]
            for j in range(12):
                t=j*3/11;l=min(2,int(t));col=(1-(t-l))*stops[l]+(t-l)*stops[l+1];parts.append((v,f[bins==j],col))
            pixels,_=draw(parts,cam,center,sc,180,185)
        x=899+i*202;im.paste(Image.fromarray(pixels),(x,330));label(d,x+90,531,title,21,True,anchor='mt')
        label(d,x+90,565,f"{traces['C01'][fr-1]['max_mm']:.3f} mm",18,False,MUTED,'mt')
    label(d,900,630,'最大局部位移（mm）',22,True)
    x0,x1,y0,y1=960,1660,698,884;top=max(4.5,max(a['max_mm'] for tr in traces.values() for a in tr)*1.05)
    def p(fr,y):return x0+(fr-1)/39*(x1-x0),y1-y/top*(y1-y0)
    for y in range(int(top)+1):
        x,yy=p(1,y);d.line([x,yy,x1,yy],fill='#d1dcd7');label(d,x-12,yy,str(y),16,False,MUTED,'rm')
    for fr in (1,6,12,24,40):
        x,y=p(fr,0);label(d,x,y+10,str(fr),16,False,MUTED,'mt')
    x,_=p(12,0);d.line([x,y0,x,y1],fill='#909e98');label(d,x+9,y0-14,'撤壓',16,False,MUTED)
    for i,(k,n,c) in enumerate([('A01','心臟','#bd6264'),('C01','左腎','#24817b'),('E09','肝臟','#9a722e')]):
        d.line([p(r['frame'],r['max_mm']) for r in traces[k]],fill=c,width=4)
        x=960+i*151;d.line([x,957,x+29,957],fill=c,width=4);label(d,x+38,944,n,18)
    label(d,1656,944,'格數（24 格／秒）',17,False,MUTED,'rt')
    im.save(ROOT/'views/Skin_section_and_pressure_v06.png',optimize=True)
if __name__=='__main__':
    p=Path(sys.argv[1]);(overview if sys.argv[2]=='poses' else detail)(p)
