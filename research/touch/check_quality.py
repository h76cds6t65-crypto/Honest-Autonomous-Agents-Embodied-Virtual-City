# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""New candidate validation matrix and public fault controls."""
from field_bench import Challenge
from field import Packet
from field_quality import Quality
import numpy as np

EXTRA={
    'weak_reverse':Challenge(mu=.08,travel=-.122,start=.508,duration=.241,target=.039),
    'weak_forward':Challenge(mu=.16,travel=.138,start=.573,duration=.285,target=.047),
    'weak_hold':Challenge(mu=.08,travel=0.,target=.053),
    'weak_unload':Challenge(mu=.16,travel=0.,target=.012),
    'ordinary':Challenge(mu=.38,travel=-.158,start=.535,duration=.208,depth=.04,target=.041),
    'ordinary_hold':Challenge(mu=.38,travel=0.,target=.028),
}


def blank(c,sigma,seed):
    rng=np.random.default_rng(seed)
    return [Packet(c.site,i,rng.normal(0,sigma,c.shape))for i in range(480)]


def main():
    from check import fixture
    from calibrate import calibrate
    p=fixture('QC',.25)
    p.update(valid=np.ones((65,65),bool).tolist(),inner_mm=(np.array(p['outer_mm'])-2.).tolist())
    c,foot=calibrate(p)
    eye=Quality(c,foot,blank(c,1e-7,541))
    out=[eye.sample(s,probe_ok=False) for s in blank(c,1e-7,88)]
    assert all(r['quality']=='BELOW_FLOOR' and r['area'] is None for r in out)
    assert all(r['motion']=='UNKNOWN' for r in out[11::12])
    assert eye.sample(None)['quality']=='UNKNOWN'
    assert eye.sample(blank(c,0.,30)[0])['quality']=='UNKNOWN'
    try:Quality(c,foot,blank(c,0.,34)[:100])
    except ValueError:pass
    else:raise AssertionError('short blank')
    print('PASS noise floor, silent probe, outage latch and invalid reference')
if __name__=='__main__':main()
