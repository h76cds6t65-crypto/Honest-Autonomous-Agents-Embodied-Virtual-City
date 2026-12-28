# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Replay the net vertical force experiment without model assets or sensor data.
Assumes a feasible balanced three-point wrench. Does not establish feasibility.
"""
import math

def smooth(x):
    t = max(0., min(x, 1.))
    return t**3 * (10. - 15.*t + 6.*t*t)

def reference(frame):
    """Metres, seconds. 24 frames up, five at rest, 24 down."""
    if frame <= 25 or frame >= 78:
        return 0., 0., 0.
    if 49 <= frame <= 54:
        return .012, 0., 0.
    sign = 1 if frame < 49 else -1
    t = ((frame-25) if sign > 0 else (78-frame))/24.
    velocity = sign*.012*30*t*t*(1-t)**2/.8
    acceleration = .012*60*t*(1-t)*(1-2*t)/(.8*.8)
    return .012*smooth(t), velocity, acceleration

def run(mass_g, feedback, hz=240):
    if not (math.isfinite(mass_g) and mass_g > 0 and isinstance(hz, int) and hz > 0 and hz % 60 == 0):
        raise ValueError("positive mass and an integer multiple of 60 Hz required")
    dt = 1./hz
    z = v = worst = highest = 0.
    for i in range(69*hz//30):
        f = 17.+i*30./hz
        mid = f+15./hz
        target, _, a = reference(mid)
        correction = 0.
        if feedback:
            correction = 3500.*(target-z-.5*dt*v) + 45.*(reference(f)[1]-v)
        weight_share = smooth(min((mid-17.)/8., (86.-mid)/8.))
        net = weight_share*(.180*(9.81+a)+correction)
        if net < 0:
            return 'tension', highest, worst, z
        acc = net/(mass_g/1000.)-9.81
        z += v*dt + .5*acc*dt*dt
        v += acc*dt
        if z <= 0.:                 # Inelastic unilateral tabletop
            z = v = 0.
        worst = max(worst, 1000.*abs(z-reference(f+30./hz)[0]))
        highest = max(highest, 1000.*z)
        if worst > .004:
            return 'registration', highest, worst, 1000.*z
    return 'vertical only', highest, worst, 1000.*z

if __name__ == '__main__':
    for mass in (180, 181, 182):
        for enabled in (False, True):
            result, top, error, last = run(mass, enabled)
            print(mass, 'g', 'feedback' if enabled else 'open', result,
                  'max error %.6f mm' % error, 'last %.6f mm' % last)
