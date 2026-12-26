import sys, os, numpy as np, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import Part
import parts_lower as L, assembly as A
from mesh import mesh_part
coarse={}
def get(n):
    fn=f'{A.CACHE}/{n}.npz'
    if os.path.exists(fn):
        d=np.load(fn); return d['v'][d['f']]
    if not coarse:
        Part.COARSE=0.5
        for k,fac in L.factories():
            if k in ('Caster','Terminal_Guard','BTS'):
                for p in fac():
                    v,f=mesh_part(p); coarse[p.name]=v[f]
        Part.COARSE=None
    return coarse[n]
t=time.time()
G=A.lower_assembly(get)
res=A.lower_checks(G, step=int(sys.argv[1]) if len(sys.argv)>1 else 30)
agg={}
for r in res:
    agg.setdefault((r[1],r[2]),[]).append((r[0],r[3],r[4]))
for k,v in agg.items(): print(k,len(v),v[0])
print('done',len(res),time.time()-t)
