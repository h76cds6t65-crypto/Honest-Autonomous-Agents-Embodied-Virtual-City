"""Draw numerical comparisons from evaluated triangles and the two replay tables."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
import plates as p

# CLI = python figures.py cache results views draw.so poses [section] [kidney] [recovery]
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
    assert [r['frame'] for r in data]==list(range(97,148))
    row=data[fr-97]
    assert row['frame']==fr
    raw=np.load(cache/f'local_{fr}.npz')
    start=np.load(cache/'local_97.npz')
    x=-45.
    canvas,brush=header(1030,'M  /  v14     •     A04    局部壓放     /     持壓第 114 格',
        '同一壓頭下，橫膈膜如何退讓',
        '右側切面 X = −45 mm，圖右是背側。兩圖為同一格、同一內皮和相同倍率，下方讀數來自完整三維網格。')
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

def kidney():
    active=read('kidney')['frames']
    neutral=read('neutral')['frames']
    assert [r['frame'] for r in active]==[r['frame'] for r in neutral]==list(range(97,148))
    canvas,brush=header(1050,'M  /  v14     •     C01 左腎與 A04 橫膈膜     /     第 97–147 格',
        '左腎受壓時，橫膈膜也有微小位移',
        '兩圖共用時間軸，縱軸刻度不同。灰帶標示壓頭保持最深位置的第 108 至 119 格。每一點皆取自順播量測。')
    def x(fr):
        return round(156+(fr-97)*26.6)
    for index,(title,series,maximum,color) in enumerate([
            ('左腎沿前後方向縮短量（mm）',[r['C01']['shortening_y_mm'] for r in active],16,blue),
            ('橫膈膜相對第 97 格的最大頂點位移（mm）',[r['A04']['peak_mm'] for r in active],.4,teal)]):
        top=285+index*330
        bottom=top+207
        def y(v):
            return int(round(bottom-207*v/maximum))
        peak=max(series)
        label(canvas,52,top-62,title,24,ink,True)
        label(canvas,845,top-60,f'峰值 {peak:.4f} mm     ·     第 147 格 {series[-1]:.5f} mm',22,color,True)
        brush.rectangle((x(108),top,x(119),bottom),fill='#eae7e1')
        for n in range(5):
            v=maximum*n/4
            brush.line((x(97),y(v),x(147),y(v)),fill='#d8d5d5',width=2)
            label(canvas,85,y(v)-10,format(v,'.1f' if index else '.0f'),19,muted)
        if index:
            pts=[(x(r['frame']),y(r['no_load_peak_mm'])) for r in neutral]
            brush.line(pts,fill=rose,width=3)
        pts=[(x(97+n),y(v)) for n,v in enumerate(series)]
        brush.line(pts,fill=color,width=4)
        for px,py in pts:
            brush.ellipse((px-3,py-3,px+3,py+3),fill=color)
        for fr in (97,104,108,114,119,126,133,140,147):
            label(canvas,x(fr)-18,bottom+15,str(fr),19,muted)
        label(canvas,x(147)+32,bottom+15,'格',18,muted)
    brushed=max(r['no_load_peak_mm'] for r in neutral)
    label(canvas,50,898,f'粉紅線為壓頭固定在遠處的對照，最大位移 {brushed:.6f} mm，在圖上貼近零線。',22,rose,True)
    brush.line((50,949,1530,949),fill=line,width=2)
    label(canvas,50,980,'量測的是模型上的幾何變化。兩件器官共用變形的內皮，這組數據無法證明左腎直接向橫膈膜傳力。',21,muted)
    canvas.save(out/'C01_A04_motion.png',optimize=True)


def recovery():
    rows=read('extended')['frames']
    track=read('recovery')
    assert [r['frame'] for r in rows]==list(range(97,196))
    display=track['frames']
    canvas,brush=header(1120,'M  /  v14     •     A04    橫膈膜     /     延長回彈觀察',
        '放開壓頭後，哪些位移還留著？',
        '兩圖量測相對第 97 格的最大頂點位移。下圖放大最後 49 格。每格的最大值可能出現在不同頂點。')
    for i,(lo,hi,ceiling,marks,title) in enumerate((
            (97,195,30,(97,108,119,133,147,159,171,183,195),'壓入、持壓與放開（mm）'),
            (147,195,1,(147,153,159,162,169,177,183,189,195),'放開後的局部殘留（mm）'))):
        top=292+i*345
        bottom=top+224
        def x(k):
            return round(142+1340*(k-lo)/(hi-lo))
        def y(v):
            return round(bottom-224*v/ceiling)
        label(canvas,52,top-66,title,25,ink,True)
        if not i:
            for xx,k,col in [(825,'原接觸修正與一次分攤',rose),(1220,'加入共同退讓',teal)]:
                brush.line((xx,top-52,xx+42,top-52),fill=col,width=5)
                label(canvas,xx+53,top-64,k,22,col,True)
            brush.rectangle((x(108),top,x(119),bottom),fill='#e6e4df')
            label(canvas,x(108)+17,top+103,'持壓',20,muted)
        else:
            v0,v1=[rows[j-97]['distributed']['peak_mm'] for j in (162,169)]
            label(canvas,832,top-64,f'第 162 至 169 格，最大值從 {v0:.3f} 回升至 {v1:.3f} mm',22,teal,True)
            brush.rectangle((x(162),top,x(169),bottom),fill='#e0efeb')
        for n in range(6):
            val=ceiling*n/5
            brush.line((x(lo),y(val),x(hi),y(val)),fill='#d6d3d3',width=2)
            label(canvas,74,y(val)-9,format(val,'.1f' if i else '.0f'),19,muted)
        for key,col in [('contact_only',rose),('distributed',teal)]:
            pts=[(x(row['frame']),y(row[key]['peak_mm'])) for row in rows[lo-97:hi-96]]
            brush.line(pts,fill=col,width=4)
            for a,b in pts:
                brush.ellipse((a-3,b-3,a+3,b+3),fill=col)
        for k in marks:
            label(canvas,x(k)-17,bottom+14,str(k),19,muted)
        label(canvas,x(hi)+33,bottom+14,'格',18,muted)
    brush.line((50,936,1530,936),fill=line,width=2)
    a,b,c=[display[str(k)]['above_0_1_mm'] for k in (147,171,195)]
    label(canvas,50,962,f'共同退讓組超過 0.1 mm 的頂點數，在第 147、171、195 格分別為 {a}、{b}、{c} 個。',25,ink,True)
    w=display['195']
    label(canvas,50,1015,f'第 147 格的同一批 {a} 點，至第 195 格的最大殘留為 {w["tracked_max_mm"]:.6f} mm。全體最大值為 {w["max_mm"]:.5f} mm。',22,teal,True)
    label(canvas,50,1062,'0.1 mm 只用來追蹤尾端分布。這組資料沒有設定生理合格線，也沒有量測回彈力。',20,muted)
    canvas.save(out/'A04_recovery.png',optimize=True)


if __name__=='__main__':
    for task in sys.argv[5:]:
        {'poses':poses,'section':section,'kidney':kidney,'recovery':recovery}[task]()
