# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Plot the trace and refinements. Does not read any individual character assets."""
from pathlib import Path
import csv,json,sys
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np

def render(out):
    with (out/'trace.csv').open() as f:r=list(csv.DictReader(f))
    get=lambda n:np.array([float(row[n]) for row in r])
    t=get('t_s')
    data=json.loads((out/'impact.json').read_text())['plate']['trials']
    paper='#fbfaf7';ink='#192844';blue='#166c72';orange='#b04725'
    mpl.rcParams.update({'font.size':11,'axes.labelcolor':ink,'text.color':ink,
        'axes.facecolor':paper,'figure.facecolor':paper,'axes.edgecolor':'#c2cad0',
        'xtick.color':ink,'ytick.color':ink,'font.family':'DejaVu Sans'})
    fig=plt.figure(figsize=(11.8,7.3))
    fig.text(.075,.925,'Press, hold and release',weight='bold',fontsize=23)
    fig.text(.075,.877,'Synthetic 40 × 40 × 20 mm block     /     192 tetrahedra     /     240 steps per second',color=blue)
    g=fig.add_gridspec(2,2,left=.087,right=.966,top=.78,bottom=.13,width_ratios=[1.55,1],hspace=.53,wspace=.32)
    a,b,c,d=fig.add_subplot(g[0,0]),fig.add_subplot(g[1,0]),fig.add_subplot(g[0,1]),fig.add_subplot(g[1,1])
    for ax in (a,b,c,d):
        ax.spines[['right','top']].set_visible(False)
        ax.grid(axis='y',lw=.6,alpha=.25)
        ax.set_axisbelow(True)
    for ax in (a,b):
        ax.set_xlim(0,1.55)
        ax.axvspan(.20,.70,color=blue,alpha=.08,lw=0)
        ax.axvspan(.70,.78,color=orange,alpha=.10,lw=0)
        ax.set_xlabel('Time (s)')
    a.set_title('Compression from gravity equilibrium',loc='left',fontsize=12,weight='bold',pad=10)
    a.plot(t,-get('mean_z_mm'),color=blue,lw=2.3)
    a.set_ylabel('Mean depth (mm)')
    a.set_ylim(-.03,.86)
    a.text(.45,.37,'Hold',ha='center',color=blue)
    a.annotate('Rebound',(.86,.092),(1.02,.39),arrowprops=dict(arrowstyle='->',color=ink),fontsize=10)
    b.set_title('Reaction falls at constant depth',loc='left',fontsize=12,weight='bold',pad=10)
    b.plot(t,get('total_normal_N'),color=orange,lw=2.3)
    b.set_ylabel('Normal force (N)')
    b.set_ylim(-.04,1.52)
    b.text(.20,1.29,'1.201 N',color=orange,fontsize=10)
    b.annotate('0.881 N',(.70,.881),(.92,1.06),arrowprops=dict(arrowstyle='->',color=ink),fontsize=10)
    c.set_title('Pointwise force error varies',loc='left',fontsize=12,weight='bold',pad=10)
    d.set_title('Impulse error decreases',loc='left',fontsize=12,weight='bold',pad=10)
    rates=sorted(map(int,data))
    for ax,key,factor,color,label in [(c,'max_point_force_difference_N',1,orange,'Max. error (N)'),
            (d,'max_cumulative_impulse_difference_Ns',1000,blue,'Max. error (mN s)')]:
        vals=[data[str(i)][key]*factor for i in rates]
        ax.bar(list(map(str,rates)),vals,width=.59,color=color)
        ax.set_xlabel('Steps per second')
        ax.set_ylabel(label)
        ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.set_ylim(0,1.20*max(vals))
        for i,val in enumerate(vals):
            ax.text(i,val+.027*max(vals),f'{val:.3f}' if factor==1 else f'{val:.2f}',ha='center',fontsize=9)
    fig.text(.075,.029,'Right panels compare with 3,840 steps/s on the same mesh. Numerical benchmark only. No human calibration.',color='#495d70',fontsize=10)
    fig.savefig(out/'press.png',dpi=136,metadata={'Software':'tissue / figure.py'})
    plt.close(fig)
if __name__=='__main__':render(Path(sys.argv[1]))
