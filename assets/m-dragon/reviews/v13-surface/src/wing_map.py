"""Display actual triangle-centre distances on the wing membrane, with constant camera within each row."""
from plates import *

def main():
    im = Image.new('RGB', (1450, 1040), base)
    d = ImageDraw.Draw(im)
    text_at(im, (40, 28), '翼膜離內皮有多遠', 45, True, serif=True)
    text_at(im, (42, 96), 'M 型 v13\u3000／\u3000逐片測量外觀左翼膜的三角面中心，到最近碰撞內皮的直線距離。', 22, color=sub)
    d.line((40, 146, 1410, 146), fill=line, width=2)
    scale = [(78, 155, 153), (148, 182, 141), (231, 182, 102), (204, 110, 90)]
    text_at(im, (42, 171), '外觀翼膜與翼骨', 24, True)
    text_at(im, (745, 171), '同一片翼膜的距離', 24, True)
    stats = json.loads((qa / 'wing_surface.json').read_text())
    for i, (fr, lbl) in enumerate([(1, '站姿'), (73, '收翼')]):
        membrane = key('surface', 'Wing_Membrane.L', fr)
        bone = key('surface', 'Wing_Bones.L', fr)
        v = geom(membrane)[0]
        ctr = (v.min(0) + v.max(0)) * 0.5
        extent = max(np.ptp(v, axis=0)[2] * 1.15, np.ptp(v, axis=0)[0] / 1.8)
        cam = Camera(660, 288, 164, ctr, extent, 3)
        y = [217, 594][i]
        im.paste(cam.paint([membrane, bone], {'Wing_Membrane.L': (175, 155, 203), 'Wing_Bones.L': (215, 207, 225)}), (42, y))
        dist = np.load(qa / f'wing_{fr}_L_dist.npy')
        colorset = {membrane: (np.digitize(dist, [2, 4, 10]), scale)}
        im.paste(cam.paint(
            [membrane, bone],
            {'Wing_Bones.L': (215, 207, 225)},
            facegroups=colorset
        ), (745, y))
        a = stats[str(fr)]
        text_at(im, (42, y + 304), lbl + f'\u3000第 {fr} 格', 22, True)
        text_at(
            im,
            (745, y + 305),
            f"超過 4 mm 的面積\u3000左 {100 * a['L']['area_fraction_over_4mm']:.1f}%\u3000右 {100 * a['R']['area_fraction_over_4mm']:.1f}%",
            20,
            color=sub
        )
    for i, (c, lbl) in enumerate(zip(scale, ['小於 2 mm', '2 至 4 mm', '4 至 10 mm', '10 mm 以上'])):
        x = 42 + 278 * i
        d.rounded_rectangle((x, 971, x + 28, 991), radius=5, fill=c)
        text_at(im, (x + 37, 966), lbl, 20)
    text_at(im, (42, 1007), '每側每姿勢 4,496 個三角面，統計按三角面面積加權。灰白色線條為翼骨。', 17, color=sub)
    im.save(out / 'Wing_Coverage.png', optimize=True)
if __name__ == '__main__':
    main()
