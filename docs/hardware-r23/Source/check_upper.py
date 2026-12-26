import os
import sys, time, json, numpy as np, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A
def get(n):
    d=np.load(f'{A.CACHE}/{n}.npz'); return d['v'][d['f']]
G=A.upper_assembly(get)
t=time.time(); res=[]
poses=[(q,0,0,l) for q in range(0,201,25) for l in (True,False)]
poses+=[(q,p,tl,True) for q in (200,) for p in (-45,) for tl in (30,)]
for q,p,tl,l in poses:
    r=A.upper_checks(G, qs=(q,), pans=(p,), tilts=(tl,), h=0.3) if (p,tl)==(0,0) else None
    if r is None:
        # head-only check vs everything
        S=A.upper_pose(G,q,p,tl,l); head=[x for x in S['moving'] if x[0] in ('pan_adapter','pan_yoke','tilt_servo','tilt_adapter','tray','camera')]
        others=S['fixed']+S['cw']+[x for x in S['moving'] if x[0] not in ('pan_adapter','pan_yoke','tilt_servo','tilt_adapter','tray','camera')]
        r=[]
        for a,ta in head:
            for b,tb in others:
                v,box=A.overlap(ta,tb,0.3)
                if v>0.3: r.append((q,p,tl,l,a,b,round(v,2),box))
        for (a,ta),(b,tb) in itertools.combinations(head,2):
            if {a,b} in ({'pan_adapter','pan_yoke'},{'pan_yoke','tilt_servo'},{'tilt_adapter','tray'},{'tray','camera'},{'tilt_adapter','camera'}): continue
            v,box=A.overlap(ta,tb,0.3)
            if v>0.3: r.append((q,p,tl,l,a,b,round(v,2),box))
    res+=r
    print('pose',q,p,tl,l,'issues',len(r),round(time.time()-t),flush=True)
agg={}
for r in res: agg.setdefault((r[4],r[5]),[]).append(r)
for k,v in agg.items(): print(k,len(v),v[0][:4],v[0][6],v[0][7])
json.dump([list(map(str,r)) for r in res],open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/upper_check.json','w'))
print('DONE',len(res))
