import os
import sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A, parts_upper as Uu
def get(n):
    d=np.load(f'{A.CACHE}/{n}.npz'); return d['v'][d['f']]
G=A.upper_assembly(get)
out=[]
def P(*a):
    s=' '.join(map(str,a)); print(s,flush=True); out.append(s)
t=time.time()
# 1) end-stop contact: tab vs rack lugs
for q in (-2.6,-3.4,0,100,200,202.6,203.4):
    S=A.upper_pose(G,q)
    car=dict(S['moving'])['carriage']; rack=dict(S['fixed'])['rack']
    v,box=A.overlap(car,rack,0.2)
    P('stop q',q,'carriage-rack overlap mm3',round(v,2),box)
# 2) changed parts vs everything over the travel (+ stop positions), lock on/off
pairs_hit=[]
for q in (-3,0,25,50,75,100,125,150,175,200,203):
    for lock in (True,False):
        S=A.upper_pose(G,q,0,0,lock)
        F=dict(S['fixed']); M=S['moving']; W=S['cw']
        chk=[]
        for a,ta in M:
            for b in ('rack','bbL','bbU'):
                chk.append((a,b,ta,F[b]))
        car=dict(M)['carriage']
        for b,tb in S['fixed']+W:
            if b not in ('rack',): chk.append(('carriage',b,car,tb))
        for a,b,ta,tb in chk:
            v,box=A.overlap(ta,tb,0.3)
            if v>0.3 and not (a=='carriage' and b=='rack' and q in (-3,203)):
                pairs_hit.append((q,lock,a,b,round(v,2),box))
    P('pose',q,'hits so far',len(pairs_hit),round(time.time()-t))
for h in pairs_hit: P('HIT',h)
P('DONE',len(pairs_hit))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/check_stops.txt','w').write('\n'.join(out))
