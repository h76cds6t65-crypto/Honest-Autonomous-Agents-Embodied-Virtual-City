# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Frozen observation-only readout. No access to rig, stimulus, time, filenames or ground truth."""
def votes(skin,relative,rate):
    if len(skin)!=2 or len(relative)!=2 or rate is None:raise ValueError('not paired')
    old=[(motion or '').startswith('SLIDE') for quality,motion in skin]
    x=sum(relative)/2
    mark=all(q=='DETECTED' for q,_ in skin) and abs(rate)>.035 and abs(x)>.002 and x*rate>0
    return old,mark
