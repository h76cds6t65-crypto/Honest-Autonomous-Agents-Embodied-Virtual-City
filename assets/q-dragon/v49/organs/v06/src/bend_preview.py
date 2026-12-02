"""Render the evaluated Blender meshes and measured displacements as a still and a slowed review movie."""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np
from PIL import Image,ImageDraw
from preview import ROOT,PAPER,INK,MUTED,label,painter,camera,framing

def frames(folder):
    return json.loads((folder/"result.json").read_text())["frames"]

def paint_kidney(draw,a,cam,center,scale,w,h):
    v=a["aligned"];f=a["f"]
    bins=np.clip((a["delta"][f].mean(axis=1)*4).astype(int),0,15)
    stops=np.array([(92,148,147),(237,195,123),(204,83,65),(145,44,59)])
    chunks=[]
    for j in range(16):
        t=j/5;k=min(2,int(t))
        chunks.append((v,f[bins==j],(1-t+k)*stops[k]+(t-k)*stops[k+1]))
    return draw(chunks,cam,center,scale,w,h)[0]

def torso(draw, a, w, h):
    # Camera framing isolates the torso while preserving every triangle on the inner skin.
    cam = camera(150, 5)
    center = np.array([0.0, 0.0, 0.416]) @ cam
    scale = h / 0.28
    body, _ = draw([(a["skin"], a["sf"], (142, 194, 193))], cam, center, scale, w, h)
    kidney, visible = draw([(a["world"], a["f"], (151, 82, 128))], cam, center, scale, w, h)
    picture = body * 0.65 + np.asarray(PAPER) * 0.35
    picture[visible] = kidney[visible]
    return Image.fromarray(picture.astype("uint8"))

def figure(folder, fixed, rows, draw):
    im=Image.new("RGB",(1600,920),PAPER);d=ImageDraw.Draw(im);cam=camera(170,5)
    label(d,50,35,"自成之境   /   Q 型龍娘 v49",22,True,MUTED)
    label(d,48,81,"左腎在彎腰時如何受壓、回彈",48,True)
    label(d,51,157,"骨盆前傾 8°，兩段脊椎分別前彎 12° 與 8°。第 12 格撤壓，到第 17 格仍維持彎腰。",22,False,MUTED)
    with np.load(folder/"frames/01.npz") as a:
        center,scale=framing(a["aligned"],cam,220,200,.90)
    d.line((538,224,538,853),fill="#becec8",width=2)
    label(d,52,225,"軀幹背側斜視",28,True);label(d,53,277,"深紫標出左腎，第 10 格。",20,False,MUTED)
    with np.load(folder/"frames/10.npz") as a:im.paste(torso(draw,a,455,375),(47,329))
    label(d,53,747,"未受壓左腎質心隨骨盆移動",21,True)
    label(d,53,797,f"{rows[9]['raw_centroid_travel_mm']:.3f} mm",29,True,"#725774")
    label(d,568,225,"同一視角的左腎表面",28,True)
    label(d,568,279,"暖色表示較大位移。近景對準腎臟的安裝座，尺度固定。",20,False,MUTED)
    for i,(fr,phase) in enumerate([(1,"未受壓"),(10,"持續受壓"),(12,"彎腰撤壓"),(40,"回復末格")]):
        x=568+i*245
        with np.load(folder/"frames"/f"{fr:02}.npz") as a:
            pix=paint_kidney(draw,a,cam,center,scale,220,200)
        im.paste(Image.fromarray(pix),(x,322))
        label(d,x+110,534,phase,21,True,anchor="mt")
        label(d,x+110,573,f"{rows[fr-1]['max_mm']:.3f} mm",18,False,MUTED,"mt")
    label(d,569,651,"最大局部位移（mm）",21,True)
    x0,x1,y0,y1=641,1513,704,824
    def xy(fr,y):return (x0+(fr-1)/39*(x1-x0),y1-y/4.6*(y1-y0))
    for tick in (0,2,4):
        _,yy=xy(1,tick);d.line((x0,yy,x1,yy),fill="#ced9d3");label(d,x0-10,yy,str(tick),15,False,MUTED,"rm")
    for fr in (1,6,12,24,40):
        xx,_=xy(fr,0);label(d,xx,y1+7,str(fr),15,False,MUTED,"mt")
    xx,_=xy(12,0);d.line((xx,y0,xx,y1),fill="#879a95");label(d,xx+8,y0-13,"撤壓",15,False,MUTED)
    for j,(tr,n,c) in enumerate([(fixed,"骨盆固定","#9d7b62"),(rows,"骨盆前傾","#197a75")]):
        d.line([xy(r["frame"],r["max_mm"]) for r in tr],fill=c,width=3)
        x=650+j*195;d.line((x,881,x+28,881),fill=c,width=4);label(d,x+38,870,n,17)
    label(d,1514,870,"格數（24 格／秒）",16,False,MUTED,"rt")
    im.save(ROOT/"views/Skin_pressure_v06.png",optimize=True)

def movie(folder,rows,draw):
    cam=camera(170,5)
    with np.load(folder/"frames/01.npz") as a:center,scale=framing(a["aligned"],cam,302,262,.87)
    pts=[(75+(r["frame"]-1)*850/39,523-r["max_mm"]*70/4.5) for r in rows]
    target=ROOT/"views/Left_kidney_bend_v06.mp4"
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","1000x588","-framerate","6","-i","-",
         "-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2","-crf","19","-movflags","+faststart",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for i,r in enumerate(rows):
            fr=r["frame"]
            im=Image.new("RGB",(1000,588),PAPER);d=ImageDraw.Draw(im)
            label(d,38,23,"自成之境   /   Q 型龍娘 v49",17,True,MUTED);label(d,37,58,"彎腰時的左腎壓放",35,True)
            label(d,40,123,"軀幹背側斜視",18,True);label(d,483,123,"腎臟表面位移",18,True)
            with np.load(folder/"frames"/f"{fr:02}.npz") as a:
                im.paste(torso(draw,a,393,257),(38,157))
                im.paste(Image.fromarray(paint_kidney(draw,a,cam,center,scale,302,262)),(465,153))
            phase="未受壓" if fr<=2 else "壓入" if fr<6 else "持續受壓" if fr<=11 else "彎腰撤壓" if fr<=17 else "起身與回復" if fr<32 else "回復末段"
            label(d,770,189,phase,23,True);label(d,770,239,f"{r['max_mm']:.3f} mm",21,True)
            label(d,770,274,"最大局部位移",16,False,MUTED);label(d,770,328,f"第 {fr:02}／40 格",16,False,MUTED)
            d.line((40,421,955,421),fill="#bccdc6",width=2)
            label(d,40,437,"局部位移",16,True)
            d.line((75,523,925,523),fill="#c1cec7");d.line(pts,fill="#bccbc7",width=2)
            if i:d.line(pts[:i+1],fill="#267d76",width=4)
            x,y=pts[i];d.ellipse((x-5,y-5,x+5,y+5),fill="#ba5c50")
            label(d,40,553,"深紫為左腎，暖色為器官受壓處。",15,False,MUTED)
            label(d,955,553,"四分之一速播放・原速 24 格／秒",15,False,MUTED,"rt")
            process.stdin.write(im.tobytes())
        process.stdin.close()
        if process.wait():raise RuntimeError("FFmpeg failed")
if __name__=="__main__":
    root=Path(sys.argv[1]).resolve();moving=root/"moving";draw=painter(root)
    rows=frames(moving);figure(moving,frames(root/"fixed"),rows,draw);movie(moving,rows,draw)
