# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""A reversible, displacement-only probe for the finite bench.
Each sample uses the same hypothetical reader with an opposite physical polarity.
Reject contradictions, never manufacture a task. No fault label or plant input.
"""
from dataclasses import dataclass
from room import integer, DT
from ledger import digest


@dataclass(frozen=True)
class Sample:
    key:str
    at:int
    arrival:int
    polarity:int
    mm:int
    unit:str='mm'
    channel:str='reversible-travel'
    uncertainty_mm:int=1


def request(context,proposed,now,*,granted):
    if (granted is not True or type(now) is not int or now!=(context.window+2)*DT or
        not integer(proposed,-45,45) or abs(proposed)<=4):return None
    return digest([vars(context),now,'reverse-check',proposed])


def review(context,proposed,now,pair,*,granted,paid):
    key=request(context,proposed,now,granted=granted)
    if not key or paid is not True:return None,'no opportunity'
    if type(pair) is not tuple or len(pair)!=2:return None,'incomplete pair'
    for s,pol in zip(pair,(1,-1)):
        if (type(s) is not Sample or s.key!=key or s.unit!='mm' or s.channel!='reversible-travel'
            or type(s.at) is not int or type(s.arrival) is not int or s.at!=now or s.arrival!=now
            or type(s.polarity) is not int or s.polarity!=pol or type(s.uncertainty_mm) is not int
            or s.uncertainty_mm!=1 or not integer(s.mm,-100,100)):
            return None,'bad sample'
    a,b=pair
    # A reversed displacement cancels, an additive readout bias does not.
    if abs(a.mm+b.mm)>a.uncertainty_mm+b.uncertainty_mm:return None,'inconsistent zero'
    indicated=context.goal_mm-proposed
    if abs(a.mm-indicated)>1 or abs(-b.mm-indicated)>1:return None,'inconsistent travel'
    return proposed,'provisional'



@dataclass(frozen=True)
class Edge:
    key:str
    at:int
    band:int
    origin:str='fixed-edge-4mm'


def edge_check(ctx,prior,now,mark,*,authorized,funded):
    """A separate, monotonic 4 mm code, conditional on a fixed mechanical datum."""
    key=request(ctx,prior,now,granted=authorized)
    if not key:return None,'no invitation'
    if funded is not True:return None,'no credit'
    if (type(mark) is not Edge or mark.key!=key or mark.origin!='fixed-edge-4mm'
        or type(mark.at) is not int or mark.at!=now or not integer(mark.band,0,125)):
        return None,'unknown anchor'
    claimed=ctx.start_mm+ctx.goal_mm-prior
    if not 0<=claimed<=500 or mark.band!=claimed//4:return None,'edge mismatch'
    return prior,'provisional only'


def mixed(ctx,prior,now,reverse,mark,*,authorized,reverse_paid,edge_paid):
    """Use the already-gated reading as a prediction. Only two extra purchases.
    No synthetic positive measurement is created. No second vote from the cached reading.
    """
    k=request(ctx,prior,now,granted=authorized)
    if not k:return None,'no invitation'
    if (reverse_paid is not True or type(reverse) is not Sample
        or type(reverse.at) is not int or type(reverse.arrival) is not int
        or reverse.at!=now or reverse.arrival!=now or reverse.key!=k
        or reverse.channel!='reversible-travel' or reverse.unit!='mm'
        or not integer(reverse.polarity,-1,-1) or not integer(reverse.uncertainty_mm,1,1)
        or not integer(reverse.mm,-100,100)):return None,'no reverse'
    if abs(ctx.goal_mm-prior+reverse.mm)>1:return None,'reverse mismatch'
    return edge_check(ctx,prior,now,mark,authorized=authorized,funded=edge_paid)
