"""Side views of the dressed v14 geometry. See README for the v14 renderer and input files."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import plates as p

width, height = 756, 838
camera = p.Camera(width, height, 90, (0, -.075, .965), 2.12, elevation=0)
bg = (249,248,245)
p.field = (235,232,238)
ink, gray, teal, clay = '#25263F', '#56596D', '#006B68', '#A63A27'
result = Image.new('RGB', (1640, 1250), bg)
d = ImageDraw.Draw(result)
def label(x,y,s,n=23,color=ink,bold=False):
    p.text_at(result,(x,y),s,n,bold,color)
data = json.loads((p.out/'clearance.json').read_text())
assert sorted(p.meta['dress']) == data['groups']['assembly']
label(48,32,'M 型龍娘穿鞋後，坐姿該怎麼落地？',45,ink,True)
label(49,104,'兩個姿勢使用同一比例與地面基準。圓點標示鞋底和尾巴的最低頂點，尚未放入椅子或求解支撐力。',24,gray)
label(1368,48,'v14   /   2026.12.12',22,gray,True)
def project(v):
    a,b,_ = camera.project(np.array([v],dtype='f'))[0]
    return (round(float(a)*width/camera.hw),round(float(b)*height/camera.hh))

for frame,x0,title in [(1,48,'站姿'),(25,836,'坐姿')]:
    y0=219
    entry=data['poses'][str(frame)]
    keys=[p.key('dress',n,frame) for n in p.meta['dress']]
    label(x0,162,title+'   ·   第 '+str(frame)+' 格',31,ink,True)
    label(x0+458,171,'前後跨度  %.1f 公分'%(entry['assembly']['size_xyz_mm'][1]/10),22,gray)
    img=camera.paint(keys)
    result.paste(img,(x0,y0))
    points={k[1]:p.geom(k)[0] for k in keys}
    for name,meshes in data['groups'].items():
        for side,func in [('min',np.min),('max',np.max)]:
            bound=func([func(points[k],axis=0) for k in meshes],axis=0)
            np.testing.assert_allclose(bound.astype('d')*1000,entry[name][side+'_mm'],atol=.001,rtol=0)
    def low(mesh):
        v=points[mesh]
        return v[np.argmin(v[:,2])]
    shoe=min((low('Shoe.L'),low('Shoe.R')),key=lambda v:v[2])
    tail=low('Tail')
    ground=y0+project([0,0,0])[1]
    d.line((x0,ground,x0+width-1,ground),fill=ink,width=3)
    label(x0+16,ground+9,'地面   0',17,gray)
    for mesh,color in [(tail,teal),(shoe,clay)]:
        x,y=project(mesh)
        x+=x0
        y+=y0
        if mesh[2]>.1:
            a=x0+89
            d.line((a,y,x,y),fill=color,width=2)
            d.line((a,y,a,ground),fill=color,width=3)
            for yy in [ground,y]:
                d.line((a-9,yy,a+9,yy),fill=color,width=3)
            label(a+14,(y+ground)//2-15,'%.1f cm'%(mesh[2]*100),24,color,True)
        d.ellipse((x-7,y-7,x+7,y+7),fill=color,outline='white',width=2)
    label(x0+8,1081,'鞋底   %.1f 公分'%(max(0,float(shoe[2]))*100),26,clay,True)
    label(x0+394,1081,'尾巴   %.2f 公分'%(tail[2]*100),26,teal,True)
    p.geom.cache_clear()
d.line((48,1144,1592,1144),fill='#CECCD3',width=2)
delta=data['poses']['25']['tail_after_rigid_shoe_alignment_mm']
assert delta < 0
label(48,1170,'若整體下移到鞋底碰地，尾巴最低點會低於地面 %.1f 公分。先配合椅面調整骨盆、雙腳與尾巴。'%(-delta/10),28,ink,True)
result.save(p.out/'support.png',optimize=True)
