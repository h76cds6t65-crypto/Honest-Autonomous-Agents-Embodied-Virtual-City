"""Quantitative sections and time series for the M14 A04 pressure diagnostics."""
from pathlib import Path
from functools import lru_cache
import sys,csv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from series import load,select,length

ink='#212a3a'
gray='#556176'
muted='#afb5bf'
rule='#d2d8d8'
paper='#faf8f3'
plum='#994066'
aque='#00766d'
blue='#385897'
amber='#b2621d'

@lru_cache(None)
def font(size,bold):
    name='Bold' if bold else 'Regular'
    return ImageFont.truetype(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc',size,index=3)
def txt(im,x,y,words,size=23,col=ink,bold=False,anchor='lt'):
    d=ImageDraw.Draw(im)
    bbox=d.textbbox((x,y),words,font=font(size,bold),anchor=anchor)
    assert bbox[0]>=0 and bbox[2]<im.width and bbox[3]<im.height,(words,bbox)
    d.text((x,y),words,font=font(size,bold),fill=col,anchor=anchor)
def header(h,slug,title,caption):
    im=Image.new('RGB',(1640,h),paper)
    d=ImageDraw.Draw(im)
    d.line((57,51,109,51),fill=aque,width=5)
    txt(im,127,39,'M  /  v14      A04    橫膈膜     •     '+slug,21,aque,True)
    txt(im,55,86,title,45,ink,True)
    txt(im,56,158,caption,23,gray)
    d.line((56,204,1584,204),fill=rule,width=2)
    return im,d

def cut(v,f,origin,axes):
    triangles=((v.astype('d')*1000-origin)@axes.T)[f]
    z=triangles[:,:,2]
    pts=triangles[(z.min(1)<=0)&(z.max(1)>0)]
    nxt=np.roll(pts,1,axis=1)
    pick=(pts[:,:,2]>0)!=(nxt[:,:,2]>0)
    assert (pick.sum(axis=1)==2).all()
    a,b=pts[pick],nxt[pick]
    p=a+(b-a)*(a[:,2]/(a[:,2]-b[:,2]))[:,None]
    return p[:,:2].reshape(-1,2,2)

def section(lab,out):
    src=lab/'normal'
    def point(fr):
        return {k:v[0] for k,v in select(src,fr,[4758]).items()}
    st=point(97)
    one,two=point(162),point(163)
    ql,qr=one['closest'],two['closest']
    x=qr-ql
    x=x/length(x)
    origin=(ql+qr)*.5
    y=one['pre']-origin
    y-=x*np.dot(y,x)
    y/=length(y)
    axes=np.stack((x,y,np.cross(x,y)))
    assert np.allclose(axes@axes.T,np.eye(3))
    gap=length(qr-ql)
    tiny=length(two['pre']-one['pre'])
    im,d=header(1120,'內皮最近點與第 4758 號頂點',
        '為什麼壓頭收回後，位移又變大了？',
        f'第 162 到 163 格，接觸前位置僅移動 {tiny:.6f} mm。內皮上的最近點從左側換到右側，兩點相距 {gap:.3f} mm。')
    top=np.load(src/'topology.npz')
    w=np.load(src/'wall_162.npz')
    wall=cut(w['v'],w['f'],origin,axes)
    start=cut(top['rest'],top['faces'],origin,axes)
    scale=142.
    for i,(fr,colour) in enumerate([(162,plum),(169,aque)]):
        left=55+780*i
        ref=point(fr)
        geo=np.load(src/f'distributed_{fr}.npz')
        vv=geo['world']
        peak=length((vv.astype('d')-top['rest'])*1000)
        assert peak.argmax()==4758
        txt(im,left,245,f'第 {fr} 格',30,ink,True)
        txt(im,left+735,246,f'頂點殘留  {peak[4758]:.5f} mm',26,colour,True,'rt')
        W,H,S=744,495,3
        sub=Image.new('RGB',(W*S,H*S),'#f0efeb')
        b=ImageDraw.Draw(sub)
        def pos(p):
            return (np.array(p)*[scale,-scale]+[W/2,137])*S
        def project(p):
            return pos(((p-origin)@axes.T)[:2])
        def draw(lines,c,width):
            l=pos(lines)
            local=l[(l[:,:,0].max(1)>0)&(l[:,:,0].min(1)<S*W)&(l[:,:,1].max(1)>0)&(l[:,:,1].min(1)<S*H)]
            for j in local:
                b.line(tuple(j.ravel()),fill=c,width=S*width)
        for offset in range(-2,3):
            xx=pos((offset,0))[0]
            b.line((xx,0,xx,S*H),fill='#e2e1dc',width=2)
        draw(start,muted,3)
        draw(cut(vv,top['faces'],origin,axes),colour,3)
        draw(wall,blue,4)
        for ix,q in enumerate((ql,qr)):
            a=project(q)
            u=project(one['pre'])
            primary=(ix==i)
            b.line((*u,*a),fill=amber if primary else '#c5c9cf',width=S*(3 if primary else 1))
            x1,y1=a
            b.ellipse((x1-8*S,y1-8*S,x1+8*S,y1+8*S),fill=amber if primary else paper,outline=amber,width=S*3)
        for q,fill,r in [(st['world'],gray,6),(ref['world'],colour,9)]:
            xx,yy=project(q)
            b.ellipse((xx-r*S,yy-r*S,xx+r*S,yy+r*S),fill=fill,outline=paper,width=2*S)
        sub=sub.resize((W,H),Image.Resampling.LANCZOS)
        txt(sub,22,24,'往接觸前的位置',19,gray)
        txt(sub,24,172,'內皮',20,blue,True)
        txt(sub,24,277,'橫膈膜',20,colour,True)
        txt(sub,204 if not i else 535,78,'落點 A' if not i else '落點 B',19,amber,True,'mt')
        bar=ImageDraw.Draw(sub)
        bar.line((27,455,27+scale,455),fill=ink,width=4)
        txt(sub,27,417,'1 mm',19,ink)
        im.paste(sub,(left,302))
    for xx,cc,t in [(55,blue,'內皮截線'),(304,amber,'實際採用的最近點'),(675,gray,'第 97 格輪廓與頂點'),(1054,plum,'第 162 格'),(1344,aque,'第 169 格')]:
        d.line((xx,845,xx+40,845),fill=cc,width=5)
        txt(im,xx+56,831,t,21,ink)
    d.line((55,894,1584,894),fill=rule,width=2)
    txt(im,55,931,'第 162–169 格的峰值都在同一個頂點。落點在第 163 格切換，接觸修正量經過多格才逐漸改變。',25,ink,True)
    txt(im,55,996,'兩圖以相同倍率及切面顯示網格交線。切面通過兩個落點與第 162 格接觸前位置。圓點為頂點投影。',21,gray)
    txt(im,55,1045,'上方橙線指向取景範圍外的查詢位置。投影未顯示離開切面的分量，標出的殘留取自三維座標。',21,gray)
    im.save(out/'section.png',optimize=True)

if __name__=='__main__':
    lab,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    section(lab,out)
