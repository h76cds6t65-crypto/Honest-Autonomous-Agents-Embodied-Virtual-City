"""Draw orthographic, co-registered reviews from Blender's evaluated vertices and triangles."""
from pathlib import Path
from functools import lru_cache
import ctypes as ct, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import maximum_filter, binary_erosion
cache, qa, out, lib = map(Path, sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
kernel = ct.CDLL(str(lib.resolve()))
ptr = ct.c_void_p
kernel.draw.argtypes = [ct.c_int, ct.c_int, ptr, ptr, ct.c_int, ptr, ptr, ptr, ptr, ptr, ptr]
angles = [('正面', 0), ('左斜前', 45), ('左側', 90), ('背面', 180), ('右斜後', -135), ('右側', -90)]
systems = dict(
    A='心肺與呼吸',
    B='血管循環',
    C='泌尿',
    D='口腔、咽、食道與胃',
    E='腸道、肝膽與胰臟',
    F='神經與內分泌',
    G='喉、感官與皮膚',
    H='免疫、肌骨與體腔',
    J='龍體結構',
    R='生殖'
)
basecolors = dict(
    A=(209, 117, 119),
    B=(171, 88, 106),
    C=(183, 118, 81),
    D=(224, 165, 113),
    E=(191, 129, 110),
    F=(201, 162, 87),
    G=(119, 151, 154),
    H=(128, 155, 132),
    J=(149, 125, 188),
    R=(201, 121, 150)
)
specific = dict(
    A01=(165, 72, 88),
    A02=(216, 135, 146),
    A03=(212, 131, 142),
    A04=(172, 109, 85),
    A08=(220, 156, 139),
    A09=(128, 165, 171),
    A10=(138, 167, 179),
    E09=(154, 87, 102),
    E10=(107, 147, 106),
    E11=(224, 174, 118),
    R05=(194, 112, 137),
    R01=(223, 169, 97),
    R02=(223, 169, 97),
    B02=(101, 140, 179),
    B03=(101, 140, 179),
    B04=(111, 148, 179),
    C01=(174, 101, 83),
    C02=(174, 101, 83),
    C03=(208, 175, 114),
    C04=(208, 175, 114)
)
omit = {'G08', 'G09', 'H06', 'H07', 'H08', 'H09', 'A08', 'A09', 'A10', 'J03', 'J04'}
field = (229, 226, 231)
base = '#f8f6f2'
dark = '#232332'
sub = '#504e62'
line = '#d4ced5'
meta = {k: json.loads((cache / k / 'objects.json').read_text()) for k in ('surface', 'organs', 'dress') if (cache / k / 'objects.json').exists()}

def key(mode, n, frame=1):
    return (mode, n, frame)

@lru_cache(None)
def font(size, bold=False, serif=False):
    family = 'Serif' if serif else 'Sans'
    weight = 'Bold' if bold else 'Regular'
    return ImageFont.truetype(f'/usr/share/fonts/opentype/noto/Noto{family}CJK-{weight}.ttc', size, index=3)

def text_at(im, xy, s, size=22, bold=False, color=dark, serif=False):
    ImageDraw.Draw(im).text(xy, s, font=font(size, bold, serif), fill=color, anchor='lt')

def page(title, subtitle):
    im = Image.new('RGB', (1570, 1170), base)
    text_at(im, (45, 29), title, 46, True, serif=True)
    text_at(im, (46, 100), subtitle, 22, color=sub)
    ImageDraw.Draw(im).line((45, 148, 1525, 148), fill=line, width=2)
    return im

def footer(im, s):
    ImageDraw.Draw(im).line((45, 1103, 1525, 1103), fill=line, width=2)
    text_at(im, (46, 1124), s, 18, color=sub)

def pos(i):
    return (45 + i % 3 * 502, 171 + i // 3 * 462)

@lru_cache(120)
def geom(k):
    mode, n, fr = k
    with np.load(cache / mode / str(fr) / (n + '.npz')) as z:
        v, f, mi = (z['v'], z['f'], z['mi'])
    face_n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    normals = np.column_stack([sum((np.bincount(f[:, j], weights=face_n[:, i], minlength=len(v)) for j in range(3))) for i in range(3)]).astype('f')
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-20)[:, None]
    return (v, f, mi, np.ascontiguousarray(normals))

def unit(x):
    return x / np.linalg.norm(x)

def colors(k, override):
    mode, n, _ = k
    original = meta[mode][n]['colors']
    count = max(1, len(original))
    if n in override:
        cols = np.tile(override[n], (count, 1))
    elif mode == 'dress':
        cols = np.asarray(original) ** 0.62 * 246
    elif mode == 'organs':
        default = np.array(specific.get(n, basecolors[n[0]]))
        m = np.array(original)
        cols = default * (0.83 + 0.28 * (m.mean(1) - m.mean())[:, None]) + 0.15 * m * 120 if len(m) else default[None, :]
    else:
        cols = np.tile((130, 188, 182) if n == 'Inner' else (242, 237, 229), (count, 1))
    return np.ascontiguousarray(np.clip(cols, 0, 255), 'f')

class Camera:

    def __init__(self, w, h, yaw, center, extent, elevation=2.5):
        self.w, self.h = (w, h)
        self.hw, self.hh = (round(w * 1.45), round(h * 1.45))
        self.scale = self.hh / extent
        self.center = np.array(center, 'f')
        y, e = np.radians([yaw, elevation])
        d = np.array([np.sin(y) * np.cos(e), -np.cos(y) * np.cos(e), np.sin(e)])
        r = unit(np.cross([0, 0, 1], d))
        u = unit(np.cross(d, r))
        self.axes = np.array([r, -u, d], 'f')
        self.light = np.array([*d, *unit(-0.52 * r + 0.59 * u + 0.61 * d)], 'f')

    def project(self, p):
        q = (p - self.center) @ self.axes.T
        q[:, 0] = q[:, 0] * self.scale + self.hw / 2
        q[:, 1] = q[:, 1] * self.scale + self.hh / 2
        return np.ascontiguousarray(q, 'f')

    def paint(self, keys, override=None, mask=False, facegroups=None):
        z = np.full((self.hh, self.hw), -1000.0, 'f')
        im = np.empty((self.hh, self.hw, 3), 'u1')
        im[:] = field
        for k in keys:
            v, f, mi, n = geom(k)
            p = self.project(v)
            rgb = colors(k, override or {})
            if facegroups and k in facegroups:
                mi, rgb = facegroups[k]
                mi = np.ascontiguousarray(mi, 'i')
                rgb = np.ascontiguousarray(rgb, 'f')
            kernel.draw(
                self.hw,
                self.hh,
                p.ctypes.data,
                f.ctypes.data,
                len(f),
                n.ctypes.data,
                self.light.ctypes.data,
                mi.ctypes.data,
                rgb.ctypes.data,
                im.ctypes.data,
                z.ctypes.data
            )
        fg = z > -990
        for dy, dx in [(2, 3), (-2, -3), (-4, 2), (3, -3)]:
            nb = np.roll(z, (dy, dx), (0, 1))
            gap = nb - z
            ix = fg & (nb > -990) & (gap > 0.0012) & (gap < 0.045)
            im[ix] = (im[ix] * 0.96).astype('u1')
        img = Image.fromarray(im).resize((self.w, self.h), Image.Resampling.LANCZOS)
        if mask:
            return (img, np.asarray(Image.fromarray(fg.astype('u1') * 255).resize((self.w, self.h), Image.Resampling.BOX)) > 127)
        return img

def fit(keys):
    lo = np.min([geom(k)[0].min(0) for k in keys], 0)
    hi = np.max([geom(k)[0].max(0) for k in keys], 0)
    span = hi - lo
    return (0.5 * (lo + hi), max(span[2] * 1.12, np.linalg.norm(span[:2]) * 402 / 477 * 1.09))

def six(title, subtitle, keys, bottom, center=None, extent=None, sensory=False):
    im = page(title, subtitle)
    if center is None:
        center, extent = fit(keys)
    for i, (lab, deg) in enumerate(angles):
        ks = [k for k in keys if k[1] != 'G08'] if sensory and i else keys
        c, h = fit(ks) if sensory else (center, extent)
        x, y = pos(i)
        im.paste(Camera(477, 402, deg, c, h).paint(ks), (x, y))
        text_at(im, (x, y + 412), lab, 23, True)
    footer(im, bottom)
    return im

def organ_keys(fr):
    return [key('organs', k, fr) for k in meta['organs'] if k[0] != 'J' and k not in omit]

def dress_keys():
    return [key('dress', k) for k in meta['dress'] if not k.startswith(('Cornea', 'Eye_Highlight'))]

def main_views():
    data = [
        (
            'White_Model',
            '白模本體',
            'M 型 v13\u3000／\u3000只有 Body 物件，以單一陶白材質檢視連續輪廓。',
            [key('surface', 'Body')],
            '站姿第 1 格\u3000｜\u3000衣物、頭髮、眼球、耳、角、翼、尾及器官均已隱藏。手足甲屬於 Body。',
            (0, -0.012, 0.914),
            1.98
        ),
        (
            'Collision_Skin',
            '骨架碰撞內皮',
            'M 型 v13\u3000／\u3000站姿的完整碰撞面，含龍角、翼根、翼骨和尾巴的包絡。',
            [key('surface', 'Inner')],
            '站姿第 1 格\u3000｜\u3000藍綠色為檢視材質。逐格厚度與交叉須由網格測量。',
            (0, 0.1, 0.958),
            2.1
        ),
        (
            'Organ_Assembly',
            '器官在身體裡的位置',
            'M 型 v13\u3000／\u3000頭頸至骨盆的裝配。鏡頭繞同一組世界座標轉動。',
            organ_keys(1),
            '遮擋結構及龍體外層已隱藏。十系統圖冊收錄全部 104 件，圖中以檢視色區分。',
            (0, -0.005, 1.408),
            0.82
        ),
        (
            'Dressed',
            '銀髮、裙裝與翼尾',
            'M 型 v13\u3000／\u3000六個方向觀察衣裝比例、肩袖和後髮的剪影。',
            dress_keys(),
            '站姿第 1 格\u3000｜\u3000漫射材質檢視，省略透明角膜與眼睛高光。原版角色渲染另見 v13 外觀預覽。',
            (0, 0.1, 0.958),
            2.13
        )
    ]
    for name, *args in data:
        six(*args).save(out / (name + '.png'), optimize=True)

def layers():
    im = page('白模、內皮與器官的相對位置', '同一鏡位疊合三層。深灰線為 Body，青綠線為碰撞內皮，彩色網格為內部裝配。')
    specs = [
        (1, 0, '站姿正面', (0, -0.008, 1.38)),
        (1, 90, '站姿左側', (0, -0.012, 1.38)),
        (1, -138, '站姿右斜後', (0, -0.005, 1.38)),
        (25, 90, '坐姿左側', (0, -0.04, 1.37)),
        (49, 45, '前彎左斜前', (0, -0.13, 1.32)),
        (73, 180, '收翼背面', (0, 0.045, 1.38))
    ]
    for i, (fr, deg, tag, ctr) in enumerate(specs):
        cm = Camera(477, 402, deg, ctr, 0.99, 1)
        body, b = cm.paint([key('surface', 'Body', fr)], mask=True)
        _, w = cm.paint([key('surface', 'Inner', fr)], mask=True)
        tissues, t = cm.paint(organ_keys(fr), mask=True)
        bg = np.array(field)
        rgba = bg + (np.asarray(body, float) - bg) * 0.28
        rgba[t] = np.asarray(tissues)[t]
        rgba[maximum_filter(b, 3) & ~b] = [98, 88, 107]
        rgba[w & ~binary_erosion(w)] = [64, 148, 140]
        x, y = pos(i)
        im.paste(Image.fromarray(rgba.clip(0, 255).astype('u1')), (x, y))
        text_at(im, (x, y + 412), tag, 23, True)
        text_at(im, (x + 143, y + 416), f'第 {fr} 格', 17, color=sub)
    footer(im, '各層共用原有世界座標，頭頸至骨盆採相同倍率。輪廓線為螢幕描邊；約 2 mm 的外皮厚度須參考實測。')
    im.save(out / 'Layers.png', optimize=True)

def appearance():
    im = Image.new('RGB', (1470, 1040), base)
    d = ImageDraw.Draw(im)
    text_at(im, (40, 27), '穿衣造型的配色試看', 45, True, serif=True)
    text_at(im, (42, 95), '左欄為 v13 材質檢視。右欄在同一網格與光源調整翼膜、圍裙荷葉邊及黑色裙邊。', 22, color=sub)
    d.line((40, 145, 1430, 145), fill=line, width=2)
    alt = {
        'Wing_Membrane.L': (160, 137, 184),
        'Wing_Membrane.R': (160, 137, 184),
        'Apron_Ruffle': (224, 217, 232),
        'Skirt_Ruffles_Black': (59, 51, 64)
    }
    for col in (0, 1):
        x = 42 + 708 * col
        text_at(im, (x, 166), 'v13\u3000原配色' if not col else '配色試看\u3000灰紫翼膜、石墨紫裙邊', 25, True)
        for i, (angle, center, span) in enumerate([(150, (0, 0.11, 1.4), 0.69), (23, (0, -0.03, 0.988), 1.99)]):
            cm = Camera(680, [330, 378][i], angle, center, span, 3)
            im.paste(cm.paint(dress_keys(), alt if col else None), (x, [218, 567][i]))
    d.line((40, 971, 1430, 971), fill=line, width=2)
    text_at(im, (42, 989), '上列看後髮和翼面的分界，下列看銀白圍裙、裙層和黑色腰封。這張圖比較材質，穿模另見實測。', 18, color=sub)
    im.save(out / 'Appearance_Study.png', optimize=True)

def atlas():
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import ImageReader
    pdf = Canvas(str(out / 'Organ_Systems.pdf'), pagesize=(942, 702), pageCompression=1)
    pdf.setTitle('M v13 | 104 components in ten organ systems | Six directions')
    for g, title in systems.items():
        ks = [key('organs', k) for k in sorted(meta['organs']) if k[0] == g]
        note = f'{len(ks)} 件\u3000／\u3000站姿裝配。各角度保留部件之間的相對位置。'
        if g == 'G':
            note = '19 件\u3000／\u3000正面含完整皮膚功能層。其餘五格隱藏 G08，放大頭頸與汗腺單元。'
        img = six(
            g + '\u3000' + title,
            note,
            ks,
            '部件 ' + ks[0][1] + '–' + ks[-1][1] + '\u3000｜\u3000各頁獨立取景。色彩用於辨識幾何結構。',
            sensory=g == 'G'
        )
        pdf.drawImage(ImageReader(img), 0, 0, width=942, height=702)
        pdf.bookmarkPage(g)
        pdf.addOutlineEntry(g + ' ' + title, g)
        pdf.showPage()
    pdf.save()
if __name__ == '__main__':
    for task in sys.argv[5:]:
        {'six': main_views, 'layers': layers, 'appearance': appearance, 'atlas': atlas}[task]()
