"""Draw the measured triangle patch at two magnifications from its actual vertices."""
import numpy as np
from PIL import Image, ImageDraw
import plates as p

key = p.key('organs', 'C02', 1)
vertices, faces, *_ = p.geom(key)
assert tuple(faces[-1]) == (24899, 24901, 24884)
patch = faces[[53326, 53327, 53328, -1]]
points = vertices[patch].astype('d') * 1000
cap = points[-1]
u = p.unit(cap[1] - cap[0])
normal = p.unit(np.cross(cap[1]-cap[0], cap[2]-cap[0]))
v = p.unit(np.cross(normal, u))
# Measure the depth from the missing face and tilt the inspection camera to expose the three sides.
apex = vertices[24876].astype('d') * 1000
if np.dot(apex - cap[0], normal) > 0:
    normal = -normal
view = p.unit(.86*normal + .5*v)
vertical = p.unit(np.cross(view, u))
flat = np.stack((points@u, -points@vertical, points@view), axis=2)
middle = (flat[:,:,:2].reshape(-1,2).max(0)+flat[:,:,:2].reshape(-1,2).min(0))/2
span = np.ptp(flat[:,:,:2].reshape(-1,2),axis=0).max()
fig = Image.new('RGB',(1450,685),p.base)
p.text_at(fig,(45,30),'右腎 · 半毫米內的缺面',44,True,serif=True)
p.text_at(fig,(46,101),'站姿原網格。四個頂點形成獨立的小塊，原有三面，新增一個三角面封住三條開邊。',23,color=p.sub)
draw = ImageDraw.Draw(fig)
draw.line((45,150,1405,150),fill=p.line,width=2)
cam=p.Camera(422,335,30,*p.fit([key]))
left=cam.paint([key])
marker=cam.project(cap.mean(0)[None,:]/1000)[0,:2]*(cam.w/cam.hw,cam.h/cam.hh)
pen=ImageDraw.Draw(left)
x,y=marker
pen.ellipse((x-12,y-12,x+12,y+12),outline='#f4efe2',width=5)
pen.ellipse((x-12,y-12,x+12,y+12),outline='#205565',width=2)
pen.line((x+10,y-6,x+40,y-30), fill='#264955',width=2)
fig.paste(left,(45,181))
p.text_at(fig,(46,535),'站姿右腎',26,True)
p.text_at(fig,(46,578),'圓圈標示缺面在整個右腎的投影位置。',19,color=p.sub)
for offset,title,count in [(502,'補面前',3),(957,'補面後',4)]:
    panel=Image.new('RGB',(448,335),p.field)
    brush=ImageDraw.Draw(panel)
    px=(flat[:,:,:2]-middle)*(245/span)+[224,141]
    for i in np.argsort(flat[:count,:,2].mean(axis=1)):
        outline='#51444b';fill=['#bd9c9f','#cfb5b2','#9e7c82','#58a398'][i]
        xy=[tuple(t) for t in px[i]]
        brush.polygon(xy,fill=fill);brush.line(xy+[xy[0]],fill=outline,width=2)
    brush.line([(25,306),(25+.1*245/span,306)],fill='#423e48',width=3)
    p.text_at(panel,(25,274),'0.1 mm',16,color=p.sub)
    fig.paste(panel,(offset,181));p.text_at(fig,(offset,535),title,26,True)
    p.text_at(fig,(offset,578),'三條開邊' if count==3 else '綠色為新增面，三條邊均已接合。',19,color=p.sub)
draw.line((45,633,1405,633),fill=p.line,width=2)
p.text_at(fig,(46,649),'三角面的放大圖使用相同的相機、倍率和四個頂點。標尺為模型的真實尺寸。',17,color=p.sub)
fig.save(p.out/'Right_Kidney_Patch.png',optimize=True)
