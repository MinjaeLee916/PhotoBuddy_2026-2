# LD21 front extension (2 halves) for the R22 deck. Robot coords (x right, y rear+, z up from ground).
import numpy as np, trimesh, json, sys
from manifold3d import Manifold, CrossSection
OUT=sys.argv[1] if len(sys.argv)>1 else '/tmp/ext/out'
P=dict(x=157.0, y0=-222.0, y1=-10.0, z0=66.0, t=10.0, lap=10.0, rc=6.0,
       pad=60.0, pad_h=7.5, cy=-180.0, m4=4.5, piv=24.0)
def box(x0,y0,z0,x1,y1,z1): return Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def zcyl(d,x,y,z0=0,z1=200,seg=48): return Manifold.cylinder(z1-z0,d/2,d/2,seg).translate([x,y,z0])
def rbox(x0,y0,x1,y1,z0,z1,r):
    cs=CrossSection.square([x1-x0-2*r,y1-y0-2*r]).translate([x0+r,y0+r]).offset(r,CrossSection.JoinType.Round if hasattr(CrossSection,'JoinType') else 2)
    return cs.extrude(z1-z0).translate([0,0,z0])
X,Y0,Y1,Z0,T,L=P['x'],P['y0'],P['y1'],P['z0'],P['t'],P['lap']; Z1=Z0+T; Zm=Z0+T/2
holes=[]
X_SKIN, Y0_SKIN = 157.0, -222.0   # 단프라 side / front wall inner faces (robot coords)
for s in (1,-1):
    for x in (121.7,147.2): holes.append((P['m4'],s*x,-24,'deck: LD06 block bolt (longer M4), rod foot'))
    for x in (64.0,78.0): holes.append((P['m4'],s*x,-27,'deck: LD05 motor mount bolt (longer M4)'))
    for dx in (21,): 
        for dy in (-21,21): holes.append((P['m4'],s*dx,P['cy']+dy,'front caster base M4'))
    for x in (44,88,132): holes.append((P['m4'],s*x,-210,'front edge: skin/column brackets'))
    for y in (-199,-155,-111,-67): holes.append((P['m4'],s*150,y,'side edge: skin/column brackets'))
    # 12/16 fix: PB18-L hole sits 18.5 from the wall face, so wall brackets need holes 18.5 inside the skin
    for x in (60,104): holes.append((P['m4'],s*x,Y0_SKIN+18.5,'12/16 PB18-L bracket to front wall'))
    for y in (-155,-111): holes.append((P['m4'],s*(X_SKIN-18.5),y,'12/16 PB18-L bracket to side wall'))
holes.append((P['m4'],0,-28,'deck: lap bolt (longer M4)'))
for y in (-60,-110,-210): holes.append((P['m4'],0,y,'lap joint L/R'))
holes.append((P['piv'],0,P['cy'],'caster pivot M8 head clearance'))
full=rbox(-X,Y0,X,Y1,Z0,Z1,P['rc'])
pad=box(-P['pad']/2,P['cy']-P['pad']/2,Z0-P['pad_h'],P['pad']/2,P['cy']+P['pad']/2,Z0+0.01)
def cut(m):
    for d,x,y,_ in holes: m=m-zcyl(d,x,y,0,200)
    return m
left = (full ^ box(-X-1,Y0-1,Z0,-L,Y1+1,Z1)) + (full ^ box(-L,Y0-1,Z0,L,Y1+1,Zm)) + (pad ^ box(-100,-400,0,0,0,100))
right= (full ^ box(L,Y0-1,Z0,X+1,Y1+1,Z1)) + (full ^ box(-L,Y0-1,Zm,L,Y1+1,Z1)) + (pad ^ box(0,-400,0,100,0,100))
left,right=cut(left),cut(right)
import os; os.makedirs(OUT,exist_ok=True)
def tm(m):
    g=m.to_mesh(); return trimesh.Trimesh(np.array(g.vert_properties)[:,:3],np.array(g.tri_verts))
info={}
for name,m in (('LD21L_Front_Extension_L',left),('LD21R_Front_Extension_R',right)):
    t=tm(m); info[name]=dict(watertight=bool(t.is_watertight),volume_cm3=round(t.volume/1000,1),bbox=[list(map(lambda v:round(float(v),1),b)) for b in t.bounds])
    # print orientation: top face (z=Z1) on the bed, pad up
    tp=t.copy(); tp.apply_transform(trimesh.transformations.rotation_matrix(np.pi,[1,0,0])); tp.apply_translation([0,0,-tp.bounds[0][2]])
    tp.apply_translation([-tp.bounds[0][0],-tp.bounds[0][1],0]); tp.export(f'{OUT}/{name}.stl')
    t.export(f'{OUT}/{name}_robot_coords.stl')
json.dump(dict(params=P,holes=[dict(d=d,x=x,y=y,use=u) for d,x,y,u in holes],parts=info),open(f'{OUT}/manifest_LD21.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(info,indent=1))
