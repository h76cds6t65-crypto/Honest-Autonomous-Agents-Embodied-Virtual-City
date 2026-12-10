"""Render one six-view page per component, with a chapter for each released system."""
import io,sys
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from PIL import Image,ImageDraw
import plates as p
chapters=p.out/'components'
chapters.mkdir(exist_ok=True)
for group in sys.argv[5:] or p.systems:
    codes=sorted(c for c in p.meta['organs'] if c[0]==group)
    canvas=Canvas(str(chapters/(group+'.pdf')),pagesize=(942,702),pageCompression=1)
    canvas.setTitle('M v14 | '+p.systems[group]+' | six views per component')
    for code in codes:
        k=p.key('organs',code)
        name=p.meta['organs'][code]['name'].split('|')[-1].strip()
        v,f,_,_=p.geom(k)
        ctr,span=p.fit([k])
        page=p.six(code+'　'+name,p.systems[group]+'　／　站姿的獨立部件。六格以相同倍率顯示。',[k],f'M 型 v14　｜　{len(f):,} 個三角面　｜　視窗垂直尺度 {span*1000:.1f} mm。檢視材質依系統著色。',ctr,span)
        stream=io.BytesIO();page.save(stream,format='JPEG',quality=84,optimize=True,subsampling=1);stream.seek(0)
        canvas.drawImage(ImageReader(stream),0,0,width=942,height=702)
        canvas.bookmarkPage(code);canvas.addOutlineEntry(code,code);canvas.showPage()
        p.geom.cache_clear()
    canvas.save()
    print(group,len(codes),flush=True)
