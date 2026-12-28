# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Use a separate normal-only run to label the nominal projected area of the fixture."""
from coupled import Coupled
from field import Gauges,SpatialCalibration,Field
from field_watch import Footprint,FLOOR
from protocol import smooth

def calibrate(profile):
    m=Coupled(profile)
    g=Gauges(m)
    c=SpatialCalibration(m,g)
    reader=Field(c)
    rows=[]
    for i in range(480):
        # One slow stroke without shear, up to the existing solver limit.
        r=m.tick(i,.06*smooth(i/479),0.)
        v=reader.read(g.sample(i,m.u))
        if v['normal']>=FLOOR and r['nominal_area_mm2']>0:
            rows.append([*Footprint.features(v),r['nominal_area_mm2']])
    return c,Footprint(m.site,rows)
