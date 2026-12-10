"""Plot measured transverse crossings on orthographic projections of the isolated Body mesh."""
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw
import plates as p
from meshcheck import Engine, Mesh, controls, islands

engine = Engine(Path(sys.argv[5]))
controls(engine)
red = '#b92f35'
blue = '#247393'
frames = {}
for frame in (1, 25, 49):
    key = p.key('surface', 'Body', frame)
    vertices, faces, *_ = p.geom(key)
    body = Mesh(engine, vertices, faces)
    pairs = engine.check(body, body, True)
    labels, _ = islands(body)
    skin = np.bincount(labels).argmax()
    in_skin = (labels[pairs['a']] == skin) & (labels[pairs['b']] == skin)
    xyz = np.column_stack([pairs[axis] for axis in 'xyz'])
    frames[frame] = key, xyz, in_skin

fig = p.page('白模的自交位置', '僅顯示 Body。紅點為主皮膚自身交叉，藍點為涉及其他嵌件的交叉。每一點取自一對實際相交的三角面。')
panels = [
    (1, '站姿正面', 0, None, None),
    (25, '坐姿左斜前', 38, None, None),
    (49, '前彎左側', 90, None, None),
    (1, '站姿 · 臉與前胸', 23, (0, -.083, 1.53), .47),
    (25, '坐姿 · 左手指與指甲', 50, (.447, -.156, .955), .21),
    (25, '坐姿 · 左前足與趾甲', 32, (.102, -.347, .405), .17),
]
for i, (frame, label, angle, center, extent) in enumerate(panels):
    key, xyz, in_skin = frames[frame]
    c, span = p.fit([key]) if center is None else (center, extent)
    cam = p.Camera(477, 402, angle, c, span)
    panel = cam.paint([key])
    brush = ImageDraw.Draw(panel)
    selected = np.ones(len(xyz), dtype=bool) if center is None else np.linalg.norm(xyz - c, axis=1) < span * .85
    pts = cam.project(xyz[selected])[:, :2] * (cam.w / cam.hw, cam.h / cam.hh)
    for mask, color in [(~in_skin[selected], blue), (in_skin[selected], red)]:
        for x, y in np.unique(np.rint(pts[mask]).astype('i'), axis=0):
            brush.ellipse((x - 1, y - 1, x + 1, y + 1), fill=color)
    x, y = p.pos(i)
    fig.paste(panel, (x, y))
    p.text_at(fig, (x, y + 412), label, 23, True)
p.footer(fig, '點位可透視遮蔽面，方便定位內摺。投影重合時會疊點，實際面對數請查驗收表。')
fig.save(p.out / 'White_Intersections.png', optimize=True)
