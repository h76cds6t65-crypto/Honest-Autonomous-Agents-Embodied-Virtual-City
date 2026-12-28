# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Local, offline routing. An old numeric receptor code is not a unique address."""
from protocol import AreaPad,drive

class Channels:
    def __init__(self,profiles,hz=480):
        self.hz=hz
        self.sites={}
        for p in profiles:
            if p['site']in self.sites:raise ValueError('duplicate site')
            self.sites[p['site']]=AreaPad(p,hz=hz)
        self.step=0
        self.failed=False
        self.previous={site:False for site in self.sites}

    def stimulus(self,step,command):
        if self.failed or step!=self.step or set(command)!=set(self.sites):
            raise ValueError('invalid batch, missing inputs are not a zero stimulus')
        for v in command.values():
            if type(v) not in (float,int) or not 0<=v<=.06:raise ValueError('normal travel')
        out={}
        try:
            for site,pad in self.sites.items():
                r=pad.tick(step,command[site])
                active=r['active']
                r['phase']=(('HOLD' if self.previous[site] else 'BEGIN') if active else
                            ('END' if self.previous[site] else 'CLEAR'))
                self.previous[site]=active
                r['source']='simulated_normal_probe'
                r['signal_kind']='strain_proxy'
                r['source_event']=site+'/normal/'+str(step)
                out[site]=r
        except Exception:
            self.failed=True
            raise
        self.step+=1
        return out

def isolation(p,q,hz=480):
    """Press A only, then both, then B only. Compare B to an independent replay."""
    bus=Channels([p,q],hz)
    solo=AreaPad(q,hz=hz)
    a,b=p['site'],q['site']
    result={'shared_code':p['receptor']==q['receptor'],'site_count':len(bus.sites),
            'a_only':0,'b_only':0,'both':0,'quiet':0,'cross_talk':0,'mismatches':0,'guarded':0}
    for cmd in [{a:0},{p['receptor']:0},{a:.025,b:None},{a:float('nan'),b:0}]:
        try:bus.stimulus(0,cmd)
        except ValueError:result['guarded']+=1
        else:raise AssertionError('unsafe input')
    for i in range(3*hz//2):
        t=(i+1)/hz
        cmd={a:drive(t),b:drive(t-.30)}
        rows=bus.stimulus(i,cmd)
        expected=solo.tick(i,cmd[b])
        if any(rows[b][k]!=v for k,v in expected.items()):result['mismatches']+=1
        if t<=.30 and (rows[b]['normal_N']!=0 or rows[b]['sustained']!=0 or rows[b]['change_per_s']!=0):
            result['cross_talk']+=1
        case={0:'quiet',1:'a_only',2:'b_only',3:'both'}[int(rows[a]['active'])+2*int(rows[b]['active'])]
        result[case]+=1
    return result
