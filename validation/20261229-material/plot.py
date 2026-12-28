# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Render public aggregate results. No trajectory or model coordinates."""
from pathlib import Path
import sys,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
base=Path(__file__).parent
g=json.loads((base/'results.json').read_text())
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'text.color':'#21304c','axes.spines.left':False,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.bottom':False,'xtick.color':'#495f78','ytick.color':'#293959'})
fig=plt.figure(figsize=(10,6.1),facecolor='#f6f8fc')
fig.text(.057,.921,'觸覺 05   /   雙指受到拉力時，回饋能減少多少滑移？',fontsize=19,weight='bold')
fig.text(.059,.855,'離線導軌試件   ·   同一初始夾持   ·   正反向各施加 18 µN 峰值拉力   ·   摩擦係數 0.45',fontsize=11)
ax=fig.add_axes([.25,.226,.68,.49],facecolor='#f6f8fc')
ax.set_xlim(0,74);ax.set_ylim(-.7,3.75)
ax.tick_params(length=0,pad=9)
ax.set_xticks([0,10,20,30,40,50,60,70])
ax.set_yticks([.14,2.86],['反向拉動','正向拉動'],fontsize=14)
ax.grid(axis='x',color='#e3e8f1',lw=1)
ax.set_axisbelow(True)
for j,(mode,txt,color) in enumerate([('cut','無回饋','#8998b3'),('force','只調整夾力','#6756a6'),('adaptive','夾力與滑動回饋','#057b71')]):
    y=np.array([2.86,.14])+.57*(1-j)
    v=[g['pairs'][k][mode]['avg_slip_mm']*1000 for k in ('pull','reverse')]
    ax.barh(y,v,height=.415,color=color)
    for pos,num in zip(y,v):ax.text(num+.8,pos,f'{num:.2f}',va='center',fontsize=11,color=color)
    fig.text(.07+.255*j,.771,'■  '+txt,color=color,fontsize=12)
fig.text(.80,.771,'單位   µm',fontsize=11)
fig.text(.058,.096,'每指先累加 0.50 至 0.90 秒內的力加權滑移量，再取兩指平均。',fontsize=11)
fig.text(.058,.044,'限制   導軌承重。低摩擦試驗未觸發額外修正，零摩擦仍無法靠應變辨識滑動。',fontsize=11,color='#874629')
fig.savefig(sys.argv[1],dpi=140)
