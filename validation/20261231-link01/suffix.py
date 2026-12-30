# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Resolve inconsistent sleep schedules without splicing an incompatible trajectory."""
import json
from day import RUN,exchange,advance,boundary,DT,C_J_K
from copy import deepcopy


class Suffix:
    def __init__(self,model,fragment):
        self.m=model
        self.state=deepcopy(fragment)
        self.port=exchange.connect(model,'M',RUN)
        self.rows=[]

    def __call__(self,t,prior,after):
        s=self.state
        if after is None:
            assert s['body']['t']==t
            return dict(t=t,prior=prior,boundary=dict(heat_mJ=dict(before=s['room']['energy_mJ'])))
        env=advance(s['room'],t,boundary(t))
        s['body'],z=exchange.step(self.m,'M',self.port,s['room'],s['body'],t,prior=='awake')
        row=dict(t=t,prior=prior,after=after,room=s['room'].copy(),boundary=env,
                 carry_mJ=s['body']['carry_mJ'],**z)
        self.rows.append(row)
        return row
