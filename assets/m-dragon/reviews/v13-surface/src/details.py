"""Draw measured crossing points and mesh-plane sections without moving either surface."""
from plates import *

def sample(name):
    rows = np.load(qa / name)
    return np.column_stack([rows[n] for n in 'xyz'])

def witness_view(cm, keys, points):
    im = cm.paint(keys)
    d = ImageDraw.Draw(im)
    for x, y in cm.project(points)[:, :2] / 1.45:
        if 0 <= x < im.width and 0 <= y < im.height:
            d.ellipse((x - 1.2, y - 1.2, x + 1.2, y + 1.2), fill='#d9482e')
    return im

def neutral_position(v, f, v0, h, side):
    t = v[f[h[side]]].astype('d')
    ref = v0[f[h[side]]].astype('d')
    u = t[:, 1] - t[:, 0]
    w = t[:, 2] - t[:, 0]
    pt = np.column_stack([h[n] for n in 'xyz']) - t[:, 0]
    dot = lambda a, b: np.einsum('ij,ij->i', a, b)
    aa, ab, bb, au, bu = (dot(u, u), dot(u, w), dot(w, w), dot(u, pt), dot(w, pt))
    det = aa * bb - ab * ab
    a = (bb * au - ab * bu) / det
    b = (aa * bu - ab * au) / det
    return ref[:, 0] + a[:, None] * (ref[:, 1] - ref[:, 0]) + b[:, None] * (ref[:, 2] - ref[:, 0])

def patch(fr, zone):
    h = np.load(qa / f'{fr}_body.npy')
    v, f, mi, _ = geom(key('surface', 'Body', fr))
    v0 = geom(key('surface', 'Body'))[0]
    p = (neutral_position(v, f, v0, h, 'a') + neutral_position(v, f, v0, h, 'b')) * 0.5
    sel = zone(p) & (mi[h['a']] != 1) & (mi[h['b']] != 1)
    return np.column_stack([h[c][sel] for c in 'xyz'])

def section_segments(k, axis, center, extent):
    v, f, _, _ = geom(k)
    u = 1 - axis
    axes = [u, 2]
    t = v[f].astype('d')
    s = t[:, :, axis] - center[axis]
    sel = (s.min(1) < 0) & (s.max(1) >= 0)
    t, s = (t[sel], s[sel])
    mask = np.zeros((len(t), 3), bool)
    points = np.empty((len(t), 3, 2))
    for i, j in ((0, 1), (1, 2), (2, 0)):
        ok = (s[:, i] < 0) != (s[:, j] < 0)
        d = s[ok, i] / (s[ok, i] - s[ok, j])
        x = t[ok, i] + d[:, None] * (t[ok, j] - t[ok, i])
        mask[:, i] = ok
        points[ok, i] = x[:, axes]
    valid = mask.sum(1) == 2
    segments = points[valid][mask[valid]].reshape(-1, 2, 2)
    margin = extent * np.array([0.75, 0.55])
    pos = center[axes]
    return segments[np.all((segments.min(1) <= pos + margin) & (segments.max(1) >= pos - margin), axis=1)]

def section(ks, cols, center, extent, axis, bar):
    w, h = (477, 337)
    ss = 2
    im = Image.new('RGB', (w * ss, h * ss), '#eae7e6')
    d = ImageDraw.Draw(im)
    center = np.array(center)
    scale = h * ss / extent

    def xy(x):
        return (x - center[[1 - axis, 2]]) * np.array([scale, -scale]) + [w * ss / 2, h * ss / 2]
    seg = [section_segments(k, axis, center, extent) for k in ks]
    for s, col in zip(seg, cols):
        for a, b in xy(s):
            d.line((tuple(a), tuple(b)), fill=col, width=4)
    q = seg[1]
    vv = q[:, 1] - q[:, 0]

    def cross2(a, b):
        return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    for a, b in seg[0]:
        u = b - a
        den = cross2(u, vv)
        with np.errstate(divide='ignore', invalid='ignore'):
            s = cross2(q[:, 0] - a, vv) / den
            t = cross2(q[:, 0] - a, u) / den
        for x, y in xy(a + s[(abs(den) > 1e-17) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1), None] * u):
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill='#d9482e')
    x, y = (16 * ss, (h - 24) * ss)
    d.line((x, y, x + bar * scale, y), fill=dark, width=3)
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    text_at(im, (15, h - 52), f'{bar * 1000:g} mm', 15, True)
    return im

def details():
    im = page('穿模發生在哪裡', 'M 型 v13\u3000／\u3000橘色標出實測交點。表面圖投影內外側的交點，剖線圖只畫指定切面。')
    body = lambda fr: key('surface', 'Body', fr)
    mouth = patch(1, lambda v: (v[:, 2] > 1.61) & (v[:, 2] < 1.65) & (abs(v[:, 0]) < 0.04))
    knee = patch(25, lambda v: (v[:, 2] > 0.53) & (v[:, 2] < 0.57) & (v[:, 0] > 0.035) & (v[:, 0] < 0.11))
    folded = np.vstack([sample('73_Body_Wing_Membrane.' + side + '.npy') for side in ['L', 'R']])
    wing = [key('surface', n, 73) for n in [
        'Body',
        'Wing_Bones.L',
        'Wing_Bones.R',
        'Wing_Membrane.L',
        'Wing_Membrane.R'
    ]]
    spec = [
        (
            witness_view(Camera(477, 337, -18, [0, -0.03, 1.65], 0.217), [body(1)], mouth),
            '嘴唇與口腔內側',
            '站姿；分開檢查應閉合的唇線與內側折疊。'
        ),
        (
            witness_view(Camera(477, 337, 142, knee.mean(0), 0.34, 8), [body(25)], knee),
            '膝後彎折',
            f'坐姿；此側局部標出 {len(knee)} 對皮膚交叉。'
        ),
        (
            witness_view(Camera(477, 337, 174, [0, 0.1, 1.32], 0.62, 4), wing, folded),
            '收翼時的背面',
            '外觀翼膜與 Body 相交，左 137、右 133 對。'
        ),
        (
            section(
                [body(25), key('organs', 'H09', 25)],
                ['#48445a', '#368f85'],
                sample('25_Body_H09.npy').mean(0),
                0.045,
                0,
                0.01
            ),
            '腹膜定位件與白模',
            '坐姿矢狀切面。深紫為 Body，青綠為 H09。'
        ),
        (
            section(
                [key('surface', 'Outer', 49), key('surface', 'Inner', 49)],
                ['#48445a', '#368f85'],
                sample('49_Inner_Outer.npy')[2],
                0.0028,
                1,
                0.0005
            ),
            '前彎的左翼根附近',
            '外包絡為深紫，內皮為青綠；刻度 0.5 mm。'
        ),
        (
            section(
                [key('organs', 'E09'), key('organs', 'A04')],
                ['#934c69', '#408d8c'],
                sample('1_A04_E09.npy').mean(0),
                0.164,
                1,
                0.025
            ),
            '橫膈膜與肝臟',
            '站姿冠狀切面。青綠為橫膈膜，紫紅為肝臟。'
        )
    ]
    for i, (photo, title, note) in enumerate(spec):
        x, y = pos(i)
        im.paste(photo, (x, y))
        text_at(im, (x, y + 350), title, 23, True)
        text_at(im, (x, y + 388), note, 18, color=sub)
    footer(im, '三角面對數會受網格密度影響。同一小區域可以貢獻多對交叉，穿入深度與缺口數須各自量測。')
    im.save(out / 'Findings.png', optimize=True)
if __name__ == '__main__':
    details()
