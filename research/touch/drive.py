# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline test rig. The drive gets a decision after sampling, never simulator truth."""
import math
from dataclasses import dataclass
from guard import Guard, Skin
from probe import Trial, position, normal, smooth
from coupled import Coupled
from pad import fem


class Monitor:
    """One settled baseline per stroke. Broken channels latch until a full new trial."""
    def __init__(self,site,hz):
        self.guard = Guard(site,hz,cycles=2)
        self.period = hz//40
        self.ref = []
        self.low = 0
        self.prev = self.z = 0.
        mat = fem.Specimen()
        self.beta = mat.tau/(mat.tau+1./hz)
        self.branch = mat.branch
        self.rate = mat.viscous_s*hz

    def sample(self, frame, compression, excitation=True):
        g = self.guard
        if g.reason:
            return g.fail(g.reason)
        if frame is None:
            return g.ingest(None)
        if (type(compression) not in (int,float) or not math.isfinite(compression)):
            return g.fail('compression')
        if type(frame) is not Skin or type(frame.step) is not int:
            return g.fail('packet')
        ans = g.ingest(frame,excitation_ok=excitation)
        if g.reason:
            return ans
        # Predict passive relaxation with the pinned material law, neglecting inertia.
        # Residual strain is not a direct force or contact measurement.
        self.z = self.beta*self.z+(1-self.beta)*compression
        residual = (compression + self.rate*(compression-self.prev)
                    + self.branch*(compression-self.z))
        self.prev = compression
        p = self.period
        if 14*p <= frame.step < 18*p:
            self.ref.append((compression,frame.sustained))
        if not 18*p <= frame.step < 38*p:
            return ans
        if frame.step==18*p:
            self.a,self.b = (sum(row[j] for row in self.ref)/(4*p) for j in (0,1))
            if min(self.a,self.b) <= 1e-6:
                return g.fail('baseline')
        c = compression/self.a
        slow = frame.sustained/self.b
        # Strain relaxation must have reached both layers. Never infer release from silence.
        self.low = self.low+1 if abs(c)<.15 and slow<.25 and abs(residual/self.a)<1e-4 else 0
        if ans is None:
            return None
        state = ans['state']
        if self.low >= p and ans["response"] < .02*sum(q[0] for q in g.reader.ref)/4:
            state = 'RELEASE'
        elif c < .55:
            state = 'UNLOADING'
        elif c > 1.8 or not .65 < slow < 1.5:
            state = 'UNKNOWN'
        return dict(ans,residual_ratio=residual/self.a,raw=ans['state'],state=state,outer_ratio=c,slow_ratio=slow,
                    direction=ans['direction'] if state=='SLIDE' else 0)


@dataclass(frozen=True)
class Case:
    distance:float=.14
    target:float=.05
    ramp:float=.15
    fault:str=''
    live:bool=False
    hz:int=480
    n:int=8
    at:float=.525


def experiment(profile,c=Case(),recover=False,material=Coupled):
    """Fault tests use one lost packet, a frozen stream, or a failed probe.
    Recalibrate only after the previous stroke, free relaxation and a healthy rest interval.
    """
    if (c.fault not in ('','drop','freeze','probe','route') or c.hz not in (240,480,960)
        or not 0 <= c.target <= .06 or c.ramp <= 0 or not .45<c.at<.95):
        raise ValueError('case')
    m = material(profile,hz=c.hz,n=c.n)
    rows = []
    for phase in range(1+int(recover)):
        gate = Monitor(profile['site'],c.hz)
        ctl = Trial(distance=c.distance,hz=c.hz,control='feedback' if c.live else 'cut')
        brake = reason = None
        monitor = []
        for i in range(c.hz*(5 if recover and phase==0 else 3)//2):
            t = (i+1)/c.hz
            if phase and i==0:
                # New bench cycle explicitly requested. Rest is checked from sensor records.
                rest = rows[-c.hz//10:]
                if not all(r['healthy'] and abs(r['outer_strain'])<1e-6 and
                           r['sustained']<1e-5 and abs(r['deep_shear'])<1e-5 for r in rest):
                    raise RuntimeError('rest not verified')
            x = position(t,ctl,brake)
            if phase:
                # At rest, leave the belt at its prior endpoint. Do not reset tissue state.
                x += rows[c.hz*5//2-1]['bulk_mm']
            depth = normal(t,ctl)*(1.+(c.target/.05-1.)*smooth((t-.50)/c.ramp))
            fault = c.fault if phase==0 and i+1>=round(c.at*c.hz) else ''
            pulse = ctl.amplitude*math.sin(2*math.pi*40*t)*smooth((t-.3)/.05)*smooth((1.-t)/.05)
            if fault=='probe' or (reason=='FAULT' and c.live):
                pulse = 0.
            r = m.tick(len(rows),depth,x+pulse)
            monitor.append(pulse)
            ok = True
            if (i+1)%gate.period==0:
                if .375<=t<=.95:
                    ok = .0010<=max(monitor)-min(monitor)<=.0014
                monitor.clear()
            v = r['gamma_outer']
            if fault=='freeze':
                v = rows[round(c.at*c.hz)-2]['gamma_outer']
            packet = Skin('wrong' if fault=='route' else r['site'],i,v,r['deep_shear'],r['sustained'])
            if fault=='drop' and i+1==round(c.at*c.hz):
                packet = None
            ans = gate.sample(packet,r['outer_strain'],ok)
            if ans and brake is None and c.live:
                if gate.guard.reason:
                    brake,reason = i,'FAULT'
                elif ans['state'] in ('SLIDE','RELEASE','UNLOADING','UNKNOWN'):
                    brake,reason = i,ans['state']
            r.update(phase=phase,t=t,bulk_mm=x,decision=ans,brake=brake,reason=reason,
                     healthy=packet is not None and packet.site==profile['site'] and packet.step==i and
                     all(math.isfinite(u) for u in (v,r['outer_strain'],r['sustained'],r['deep_shear'])),
                     read_gamma=v if packet else None)
            rows.append(r)
    return rows
