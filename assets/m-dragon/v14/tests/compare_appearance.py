"""Side-by-side model evidence under the same orthographic projection and illumination."""
from pathlib import Path
import json,sys
import plates as p
from PIL import Image,ImageDraw
import numpy as np
new=p.cache
old=Path(sys.argv[5])
def switch(root):
    p.geom.cache_clear()
    p.cache=root
    p.meta={k:json.loads((root/k/'objects.json').read_text()) for k in ('organs','dress','surface') if (root/k/'objects.json').exists()}
def scene(keys,frame):
    return [(m,n,frame) for m,n,_ in keys]
img=Image.new('RGB',(1600,1110),p.base)
d=ImageDraw.Draw(img)
p.text_at(img,(38,28),'大型龍娘　翼根與裙裝',46,True,serif=True)
p.text_at(img,(39,98),'兩版使用相同姿勢、鏡位與光線。上排從斜後方看翼根，下排從斜前方看收翼時的袖口與裙襬。',23,color=p.sub)
d.line((40,147,1560,147),fill=p.line,width=2)
for col,(root,title) in enumerate([(old,'v13　原模型'),(new,'v14　修形後')]):
    switch(root)
    x=40+col*775
    p.text_at(img,(x,169),title,29,True)
    for row,(fr,ang,ctr,span,h) in enumerate([(1,147,(0,.075,1.39),.77,333),(73,26,(0,.065,1.02),2.10,447)]):
        cam=p.Camera(747,h,ang,ctr,span,4)
        img.paste(cam.paint(scene(p.dress_keys(),fr)),(x,220 if row==0 else 580))
    p.geom.cache_clear()
d.line((40,1047,1560,1047),fill=p.line,width=2)
p.text_at(img,(41,1064),'v14 調整後袖的體積、翼根穿出的開口與收翼幅度，翼膜改為灰紫色。透明角膜和眼部高光省略。',19,color=p.sub)
img.save(p.out/'Comparison.png',optimize=True)
