"""Draw numerical comparisons from evaluated triangles and the two replay tables."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
import plates as p

# CLI = python figures.py cache results views draw.so poses [section] [kidney]
cache, results, out = map(Path,sys.argv[1:4])
p.meta['organs']={'A04':{'colors':[[.38,.22,.17],[.75,.66,.56]]}}
p.field=(239,237,234)
ink='#252534'
muted='#555367'
rose='#af315d'
blue='#30558b'
teal='#0a7169'
line='#d2cdd2'
cream='#faf8f4'
def read(name):
    return json.loads((results/(name+'.json')).read_text())

def label(page,x,y,text,size=23,col=ink,bold=False):
    ImageDraw.Draw(page).text((x,y),text,font=p.font(size,bold),fill=col,anchor='lt')


def header(h, tag, title, summary):
    canvas=Image.new('RGB',(1580,h),cream)
    brush=ImageDraw.Draw(canvas)
    brush.line((50,40,103,40),fill=teal,width=5)
    label(canvas,119,28,tag,20,teal,True)
    label(canvas,48,77,title,43,ink,True)
    label(canvas,50,150,summary,23,muted)
    brush.line((50,196,1530,196),fill=line,width=2)
    return canvas,brush


def poses():
    report=read('poses')['poses']
    canvas,brush=header(1054,'M  /  v14     •     A04    橫膈膜     /     前彎第 49 格',
        '分攤接觸位移後，摺入的面減少了多少？',
        '玫紅色標出同一連通塊內互相穿越的三角面。兩列使用相同鏡位、比例和材質色，計數包含背面及遮蔽處。')
    a,b=[np.load(cache/f'{k}_49.npz') for k in ('baseline','candidate')]
    pts=np.vstack([a['v'],b['v']])
    center=(pts.min(0)+pts.max(0))*.5
    spread=np.ptp(pts,axis=0)
    extent=max(spread[2]*1.45,np.linalg.norm(spread[:2])*.74)
    key=p.key('organs','A04',49)
    angles=[('左斜前',45),('左側',90),('右斜後',-135)]
    for i,(t,angle) in enumerate(angles):
        label(canvas,243+431*i,222,t,23,ink,True)
    for row,(title,z,stage) in enumerate([('原版',a,'baseline'),('可動候選',b,'candidate')]):
        geom=p.prepare_geometry(z['v'],z['f'],z['mi'])
        flags=np.zeros(len(z['f']),'i')
        hit=z['hit']
        assert len(hit)==report['49'][stage]['within']
        flags[np.union1d(hit['a'],hit['b'])]=1
        y=263+row*280
        label(canvas,50,y+77,title,27,ink,True)
        label(canvas,50,y+126,format(len(hit),',')+' 對',26,rose,True)
        for i,(_,angle) in enumerate(angles):
            camera=p.Camera(420,265,angle,center,extent,elevation=11)
            tile=camera.paint([key],geometry={key:geom},
                    facegroups={key:(flags,[[205,174,143],[183,44,88]])})
            x=243+i*431
            if i==0:
                length=round(.02*camera.scale*camera.w/camera.hw)
                ImageDraw.Draw(tile).line((16,243,16+length,243),fill=ink,width=3)
                label(tile,16,215,'20 mm',16)
            canvas.paste(tile,(x,y))
    brush.line((50,840,1530,840),fill=line,width=2)
    label(canvas,50,865,'同塊自交面對',20,muted,True)
    for i,(key,title) in enumerate(zip(('1','25','49','73'),('站姿','坐姿','前彎','收翼'))):
        row=report[key]
        x=243+i*324
        label(canvas,x,865,title,21,muted,True)
        label(canvas,x,903,f"{row['baseline']['within']:,} → {row['candidate']['within']:,}",27,ink,True)
    label(canvas,50,990,'同塊自交與穿越內皮分開計算。四個姿勢下，原版與候選的橫膈膜對內皮均為 0 對。',21,muted)
    canvas.save(out/'A04_folds.png',optimize=True)


def cut(v,f,x):
    """Exact linear intersection of triangle edges with a plane x=constant."""
    t=v[f].astype('d')*1000
    mask=(t[:,:,0].min(1)<x)&(t[:,:,0].max(1)>x)
    a=t[mask]
    b=np.roll(a,1,axis=1)
    ok=(a[:,:,0]<x)!=(b[:,:,0]<x)
    assert np.all(ok.sum(1)==2)
    first,second=a[ok],b[ok]
    pts=first+(second-first)*((x-first[:,0])/(second[:,0]-first[:,0]))[:,None]
    return pts[:,1:3].reshape(-1,2,2)


def section():
    data=read('local')['frames']
    fr=114
    row=data[fr-97]
    assert row['frame']==fr
    raw=np.load(cache/f'local_{fr}.npz')
    start=np.load(cache/'local_97.npz')
    x=-45.
    canvas,brush=header(1030,'M  /  v14     •     A04    局部壓放     /     持壓第 114 格',
        '同一壓頭下，橫膈膜如何退讓',
        '從右側看 X = −45 mm 的切面，圖右是背側。兩圖為同一格、同一內皮和相同倍率，下方讀數來自完整三維網格。')
    wall=cut(raw['wall'],raw['wall_faces'],x)
    probe=cut(raw['probe'],raw['probe_faces'],x)
    rest=cut(start['distributed'],start['faces'],x)
    for i,(k,t,col) in enumerate([('contact_only','只用原接觸修正與一次分攤',rose),('distributed','加入局部共同退讓',teal)]):
        left=50+i*756
        label(canvas,left,225,t,26,ink,True)
        img=Image.new('RGB',(3*724,3*436),'#f0efeb')
        b=ImageDraw.Draw(img)
        def linework(a,c,lw):
            q=(a-[32.,1250.])*[5.,-5.]+[362.,218.]
            for line in q:
                b.line(tuple((line*3).ravel()),fill=c,width=lw*3)
        linework(rest,'#b7b3bb',1)
        linework(probe,'#b67736',2)
        linework(wall,blue,3)
        linework(cut(raw[k],raw['faces'],x),col,2)
        img=img.resize((724,436),Image.Resampling.LANCZOS)
        ImageDraw.Draw(img).line((22,411,122,411),fill=ink,width=3)
        label(img,22,380,'20 mm',17)
        canvas.paste(img,(left,276))
        label(canvas,left,743,f"穿越內皮  {row[k]['cross']:,} 對",27,col,True)
        label(canvas,left+345,746,f"最大位移  {row[k]['peak_mm']:.2f} mm",22,muted)
    for idx,(t,c) in enumerate([('內皮',blue),('壓頭','#b67736'),('第 97 格輪廓','#99939e'),('對照組橫膈膜',rose),('候選橫膈膜',teal)]):
        j=50+idx*290
        brush.line((j,835,j+39,835),fill=c,width=5)
        label(canvas,j+54,823,t,21,ink)
    brush.line((50,885,1530,885),fill=line,width=2)
    a,b=[sum(d[k]['cross']>0 for d in data) for k in ('contact_only','distributed')]
    label(canvas,50,916,f'全段 51 格中有穿越的影格數由 {a} 格變成 {b} 格。數值只適用於這組壓頭位置與行程。',23,ink,True)
    label(canvas,50,971,'輪廓取自三角面與切平面的交線。這項試驗使用指定位移，未校準壓力、材料或器官間傳力。',20,muted)
    canvas.save(out/'A04_section.png',optimize=True)

if __name__=='__main__':
    for task in sys.argv[5:]:
        {'poses':poses,'section':section}[task]()
