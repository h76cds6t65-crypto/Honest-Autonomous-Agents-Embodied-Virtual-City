"""Arrange three native renders at their original raster resolution for the model's front page."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

views = Path(sys.argv[1])
background = '#f8f7f3'
ink = '#26222c'
secondary = '#554e59'
page = Image.new('RGB', (1527, 539), background)
canvas = ImageDraw.Draw(page)
def font(size, weight):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+weight+'.ttc',size,index=3)
panels = [
    ('Dressed.png',1,'穿衣外觀','左斜前方 · 翼根、肩袖與裙襬'),
    ('White_Model.png',1,'白模本體','左斜前方 · 只顯示 Body 與內建手足甲'),
    ('Layers.png',1,'內皮與器官','站姿左側放大 · 三層共用世界座標'),
]
for i, (name, index, title, note) in enumerate(panels):
    left=27 + 501*i
    x=45 + (index%3)*502
    y=171 + (index//3)*462
    with Image.open(views/name) as im:
        tile=im.crop((x,y,x+477,y+402)).convert('RGB')
    page.paste(tile,(left,23))
    canvas.text((left,444),title,font=font(29,'Bold'),fill=ink,anchor='lt')
    canvas.text((left,493),note,font=font(18,'Regular'),fill=secondary,anchor='lt')
page.save(views/'Overview.png',optimize=True)
