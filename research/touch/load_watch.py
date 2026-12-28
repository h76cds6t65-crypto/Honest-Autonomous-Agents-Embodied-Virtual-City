# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Pressure-change diagnostic. An advisory only. Does not drive the strip or claim direction."""


class LoadWatch:
    def __init__(self):
        self.ref = []
        self.run = 0

    def update(self,d):
        if not d:
            return None
        if d.get('fault'):
            self.run = 0
            return 'UNKNOWN'
        if d['state']=='REFERENCE':
            self.ref.append(d['response'])
        if 'residual_ratio' not in d:
            return None
        if d['state']=='RELEASE':
            self.run = 0
            return 'RELEASE'
        if len(self.ref)!=4 or min(self.ref)<1e-6 or max(self.ref)>1.35*min(self.ref):
            return 'UNKNOWN'
        # A very weak contact can also attenuate the shear probe. Retain a dead band.
        load = d['residual_ratio']
        amp = d['response']/(sum(self.ref)/4)
        if not .001 <= load <= 2.:
            self.run = 0
            return 'UNKNOWN'
        threshold = .02 if load < .2 else .25
        self.run = self.run+1 if amp<threshold else 0
        return 'LIKELY_SLIDE' if self.run>=2 else 'UNRESOLVED'
