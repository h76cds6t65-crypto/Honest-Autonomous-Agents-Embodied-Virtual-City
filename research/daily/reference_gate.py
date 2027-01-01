# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A two-sample zero-travel reference on a simulated readout."""
from dataclasses import dataclass
from ledger import digest
from lab_day import prepare_work
from room import DT


@dataclass(frozen=True)
class Echo:
    scope: str
    at: int
    arrived: int
    sign: int
    reading: int
    unit: str = 'mm'
    available: bool = True


def scope(ctx):
    return digest(['stationary-reference',ctx.subject().run,ctx.viewer,ctx.book,
                   ctx.version,ctx.window,ctx.subject().form])


def decide(ctx, candidate, echoes, *, now, granted, funded, calibrated_path):
    """The judge cannot see the drive, gain, world, endpoint, arm name or scoring key."""
    if not all(v is True for v in (granted,funded,calibrated_path)):
        return None, 'not_available'
    if type(now) is not int or now != (ctx.window+2)*DT:
        return None, 'clock'
    if type(echoes) is not tuple or len(echoes)!=2:
        return None, 'incomplete'
    # Reuse daily/04's two-window calibration rule on a disposable monitor.
    # A successful reference never unlocks the actual hand.
    n = dict(request=None,lock='diagnostic',samples_ok=0,check=None)
    for i,e in enumerate(echoes):
        t=ctx.window+i
        sign=1 if t%2 else -1
        if (type(e) is not Echo or e.scope!=scope(ctx) or e.available is not True
            or any(type(x) is not int for x in (e.at,e.arrived,e.sign,e.reading))
            or e.unit!='mm' or e.at!=(t+1)*DT or not e.at<=e.arrived<=now or e.sign!=sign):
            return None,'unusable'
        ok=e.reading==0
        prepare_work(n,t,dict(feedback='OK' if ok else 'missing',
                               calibration=e.sign if ok else None),{})
    if n['lock'] is not None:
        return None,'reference_drift'
    if candidate.proposal is None:
        return None, candidate.reason
    return candidate.proposal,'offer_only'
