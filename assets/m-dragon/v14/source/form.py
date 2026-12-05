"""Fitting fields in the standing M model's world coordinates, in metres."""
import numpy as np


def step(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def puff(v):
    p = v.copy()
    start, reach = .032, .054
    excess = np.maximum(0, v[:, 1] - start)
    p[:, 1] = np.minimum(v[:, 1], start) + reach * np.tanh(excess / reach)
    return p


def hip_lining(v):
    p = v.copy()
    w = np.exp(-((v[:, 0] + .0245) / .021) ** 2 - ((v[:, 2] - 1.038) / .025) ** 2)
    p[:, 1] += .0075 * w * step((-.008 - v[:, 1]) / .014)
    return p


def diaphragm(v):
    anchor = np.array([0., -.02, 1.30])
    affine = np.array([[1., 0., 0.], [0., .94, -.37], [-.055, -.16, .57]])
    return (v - anchor) @ affine.T + anchor + np.array([0., .002, .012])


def liver(v):
    p = v.copy()
    x, y, z = v.T
    right = step((.014 - x) / .034)
    left = step((x - .018) / .007)
    p[:, 2] -= right * .37 * np.maximum(0, z - 1.183) ** 1.08 / (.13 ** .08)
    p[:, 2] -= left * .70 * np.maximum(0, z - 1.260)
    return p


def throat(v):
    p = v.copy()
    z = v[:, 2]
    p[:, 1] += step((z - 1.360) / .030) * (.006 + .007 * np.exp(-((z - 1.392) / .018) ** 2))
    p[:, 1] += .004 * np.exp(-((z - 1.404) / .013) ** 2)
    lower = np.exp(-((z - 1.267) / .017) ** 2) * step((z - 1.252) / .007)
    p[:, 0] += .0015 * lower
    p[:, 1] += .0025 * lower
    return p


def pharynx(v):
    p = v.copy()
    p[:, 1] += .006 * (1 - step((v[:, 2] - 1.488) / .038))
    return p


def trachea(v):
    p = v.copy()
    p[:, 1] -= .010 * step((v[:, 2] - 1.401) / .016)
    return p


# The lower pulmonary branches in the transferred Q geometry extended below the M diaphragm.
# The gradient is positive everywhere and tapers to zero displacement at the upper anchor.
vascular_parameters = {
    'B05': (1.330, .62), 'B06': (1.347, .85),
    'B07': (1.330, .62), 'B08': (1.345, .66),
    'B09': (1.340, .54),
}


def vessel(v, code):
    p = v.copy()
    if code == 'B10':
        p[:, 2] -= .0025
    else:
        level, fraction = vascular_parameters[code]
        low = np.maximum(0., level - v[:, 2])
        p[:, 2] += fraction * low ** 2 / (low + .002)
    return p
