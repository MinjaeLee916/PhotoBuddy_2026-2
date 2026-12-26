import json, sys, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.patches as pa, trimesh, numpy as np
out=sys.argv[1]; m=json.load(open(out+'/manifest_LD21.json')); P=m['params']
fig,ax=plt.subplots(1,2,figsize=(13,6.2),gridspec_kw=dict(width_ratios=[1.35,1]))
a=ax[0]
a.add_patch(pa.Rectangle((-156,-45),312,300,fc='#dfe6ee',ec='#7a8796',lw=1,zorder=0))
a.text(0,55,'R22 deck LD01-04 (unchanged)',ha='center',color='#55606e',fontsize=10)
a.add_patch(pa.FancyBboxPatch((-157,P['y0']),314,P['y1']-P['y0'],boxstyle='round,pad=0,rounding_size=6',fc='#f3c98b',ec='#a7783a',alpha=.85,lw=1.2,zorder=1))
a.add_patch(pa.Rectangle((-30,P['cy']-30),60,60,fc='none',ec='#a7783a',ls='--',lw=1,zorder=2))
a.plot([0,0],[P['y0'],P['y1']],color='#7a4f17',lw=.8,ls=':'); a.axvspan(-10,10,ymin=0,ymax=0,alpha=0)
a.add_patch(pa.Rectangle((-10,P['y0']),20,P['y1']-P['y0'],fc='#7a4f17',alpha=.12,ec='none'))
col={'deck':'#c92a2a','front caster':'#1864ab','caster pivot':'#1864ab','front edge':'#2b8a3e','side edge':'#2b8a3e','lap':'#7a4f17'}
for h in m['holes']:
    c=next(v for k,v in col.items() if h['use'].startswith(k))
    a.add_patch(pa.Circle((h['x'],h['y']),h['d']/2,fc='white',ec=c,lw=1.6,zorder=3))
for s in (1,-1):
    a.add_patch(pa.Rectangle((s*170.5 if s>0 else -209.5,-42.5),39,85,fc='#333',alpha=.25,ec='none'))
a.annotate('rod foot',xy=(134.5,-24),xytext=(85,-62),arrowprops=dict(arrowstyle='->'),fontsize=9)
a.annotate('rod foot',xy=(-134.5,-24),xytext=(-185,-62),arrowprops=dict(arrowstyle='->'),fontsize=9)
a.set_xlim(-230,230); a.set_ylim(70,-240); a.set_aspect('equal'); a.grid(alpha=.25)
a.set_title('Top view, robot coords (front = up). Wheel axle y=0',fontsize=10)
a.set_xlabel('x mm'); a.set_ylabel('y mm (front -)')
from matplotlib.lines import Line2D
a.legend(handles=[Line2D([],[],marker='o',ls='',mfc='white',mec=c,ms=8,label=l) for l,c in
 [('existing deck bolts x9 (longer M4)','#c92a2a'),('front caster: 4xM4 + pivot D24','#1864ab'),('skin/column brackets (44 pitch)','#2b8a3e'),('L/R lap joint M4','#7a4f17')]],loc='upper center',bbox_to_anchor=(0.5,-0.12),ncol=2,fontsize=8)
b=ax[1]
y0,y1=P['y0'],P['y1']; z0=P['z0']; t=P['t']
b.add_patch(pa.Rectangle((-45,56),300,10,fc='#dfe6ee',ec='#7a8796'))
b.add_patch(pa.Rectangle((y0,z0),y1-y0,t,fc='#f3c98b',ec='#a7783a'))
b.add_patch(pa.Rectangle((P['cy']-30,z0-P['pad_h']),60,P['pad_h'],fc='#f3c98b',ec='#a7783a'))
b.add_patch(pa.Rectangle((P['cy']-30,56),60,2.5,fc='#222',ec='none'))
b.add_patch(pa.Rectangle((P['cy']-28,45),56,11,fc='#cfd8e3',ec='#555'))
b.add_patch(pa.Circle((P['cy']+18,16),16,fc='#cfd8e3',ec='#555'))
b.add_patch(pa.Circle((0,42.5),42.5,fc='none',ec='#333'))
b.plot([-240,270],[0,0],color='k',lw=1)
for txt,xy,xyt in [('LD21 plate 10 (on deck)',(-120,71),(-235,110)),('printed pad 7.5',(-195,62),(-235,92)),('rubber 2-3',(-175,57),(-110,30)),
                   ('R22 caster set (2nd, unchanged files)',(-180,40),(-235,-22)),('R22 deck 56-66',(100,61),(60,100)),('wheel',(0,80),(30,130))]:
    b.annotate(txt,xy=xy,xytext=xyt,fontsize=8,arrowprops=dict(arrowstyle='->',lw=.7))
b.set_xlim(-240,270); b.set_ylim(-35,150); b.set_aspect('equal'); b.grid(alpha=.25)
b.set_title('Side section (z from ground)',fontsize=10); b.set_xlabel('y mm')
plt.tight_layout(); plt.savefig(out+'/LD21_front_extension.png',dpi=130)
