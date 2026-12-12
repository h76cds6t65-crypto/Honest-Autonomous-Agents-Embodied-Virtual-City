"""Draw the two bowed diaphragms at identical world-space camera positions.
Arguments: current cache, QA folder, output, draw.so, previous A04 bow NPZ,
check.so, previous containment CSV, current containment CSV.
"""
import csv
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import plates as p
from meshcheck import Engine, Mesh, controls, islands

old_path,library,previous_table,current_table=map(Path,sys.argv[5:9])
eng=Engine(library)
controls(eng)
key=p.key('organs','A04',49)
with np.load(old_path) as data:
    old=p.prepare_geometry(data['v'],data['f'],data['mi'])
new=p.geom(key)
assert np.array_equal(old[1],new[1]) and np.array_equal(old[2],new[2])
points=np.vstack((old[0],new[0]))
low,high=points.min(0),points.max(0)
middle=(low+high)/2
span=high-low
extent=max(span[2]*1.20,np.linalg.norm(span[:2])*.73)
canvas=Image.new('RGB',(1400,886),p.base)
brush=ImageDraw.Draw(canvas)
p.text_at(canvas,(43,28),'橫膈膜修形前後',43,True,serif=True)
p.text_at(canvas,(45,97),'前彎第 49 格　／　同鏡位、同倍率。玫紅色標記同一連通塊中互相穿越的三角面。',22,color=p.sub)
brush.line((44,145,1355,145),fill=p.line,width=2)
angles=[('左斜前',45),('左側',90),('右斜後',-135)]
for i,(title,yaw) in enumerate(angles):
    p.text_at(canvas,(168+404*i,165),title,22,True)
counts=[]
for row,(label,geometry) in enumerate([('修形前',old),('修形後',new)]):
    v,f,mi,_=geometry
    mesh=Mesh(eng,v,f)
    pairs=eng.check(mesh,mesh,True)
    groups,_=islands(mesh)
    hits=pairs[groups[pairs['a']]==groups[pairs['b']]]
    counts.append(len(hits))
    marked=np.zeros(len(f),'i')
    marked[np.union1d(hits['a'],hits['b'])]=1
    y=205+row*269
    p.text_at(canvas,(45,y+86),label,25,True)
    p.text_at(canvas,(46,y+127),f'{len(hits):,} 對',18,color=p.sub)
    for i,(_,yaw) in enumerate(angles):
        cam=p.Camera(382,250,yaw,middle,extent,elevation=11)
        tile=cam.paint([key],facegroups={key:(marked,[[201,171,141],[190,55,97]])},geometry={key:geometry})
        if i==0:
            length=round(.020*cam.scale*cam.w/cam.hw)
            ImageDraw.Draw(tile).line((13,229,13+length,229),fill='#4b4245',width=3)
            p.text_at(tile,(13,205),'20 mm',13,color=p.sub)
        canvas.paste(tile,(161+i*404,y))
def critical(table):
    with table.open() as f:
        return {int(r['frame']):int(r['crossing_triangle_pairs']) for r in csv.DictReader(f) if r['component_id']=='A04' and r['frame'] in ('45','48')}
before,after=critical(previous_table),critical(current_table)
brush.line((44,742,1355,742),fill=p.line,width=2)
p.text_at(canvas,(46,773),'穿越內皮的面對',23,True)
p.text_at(canvas,(309,775),f'第 45 格　{before[45]} → {after[45]} 對　　　第 48 格　{before[48]} → {after[48]} 對',22)
p.text_at(canvas,(46,836),'表面著色依三角面檢查結果。每對自交可能共用三角面。影像只顯示當前鏡位可見的部分。',17,color=p.sub)
canvas.save(p.out/'Diaphragm_Repair.png',optimize=True)
print('Bowed diaphragm:',counts,'wall:',before,after)
