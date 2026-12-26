import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A, parts_upper as Uu, parts_lower as Lw
from render_asm import colour
from splat import render
from PIL import Image
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
OUT=sys.argv[1]
def get(n):
    d=np.load(f'{A.CACHE}/{n}.npz'); return d['v'][d['f']]
G=A.upper_assembly(get)
def up(q,pan=0,tilt=0,lock=True):
    S=A.upper_pose(G,q,pan,tilt,lock); return [(a,t,colour(a)) for a,t in S['fixed']+S['moving']+S['cw']]
zs=Uu.zs
ims=[]
for q in (0,100,200):
    lab=[('섹터기어',(13,Uu.U['yg'],zs(q)+60)),('고정 랙',(13,140,zs(q)-90)),('카메라',(-10,-110,zs(q)+120)),('추통',(-15,200,Uu.U['top_z0']-30-q-60)),('잠금 서보',(-60,112,zs(q)-40))] if q==100 else None
    ims.append(render(up(q),elev=18,azim=-130,size=(700,950),title=f'승강 q={q}mm · 렌즈 z={zs(q)+110:.0f}',labels=lab,font=FONT))
W=sum(i.width for i in ims); H=max(i.height for i in ims)
canvas=Image.new('RGB',(W,H),'white'); x=0
for i in ims: canvas.paste(i,(x,0)); x+=i.width
canvas.save(f'{OUT}/Camera_Lift_q0_q100_q200.png')
sub=[(a,t,c) for a,t,c in up(100,30,20) if a in ('carriage','gear','lift_adapter','lift_servo','rack','lock_servo','lock_adapter','carrier','pin','bbL','bbU','bush1-32','bush-1-32','bush116','bush-116','rod1','rod-1','limit96','limit316')]
im=render(sub,elev=25,azim=40,size=(1100,900),title='구동부: 캐리지 위 서보 → 섹터기어 → 고정 랙 / 잠금 핀 → 백본 구멍',font=FONT,
          labels=[('섹터기어 r80',(13,Uu.U['yg']+40,zs(100)+60)),('고정 랙',(13,140,zs(100)+100)),('잠금 핀',(-62,150,zs(100)+25)),('승강 서보',(50,45,zs(100)+20))])
im.save(f'{OUT}/Camera_Lift_detail.png')
L=A.lower_assembly(get)
items=[(a,t,colour(a)) for a,t in L['static']+L['rot_R']+L['rot_L']+L['caster_swivel']+L['caster_wheel']]
im1=render(items,elev=28,azim=-125,size=(1000,800),title='하단 구동부',font=FONT)
sub=[(a,t,c) for a,t,c in items if not a.startswith(('deck','tray','guard','battery','bts'))]
im2=render(sub,elev=-30,azim=-100,size=(1000,800),title='아래에서 본 구동축 (데크·배터리 숨김)',font=FONT,
           labels=[('모터',(-50,0,20)),('커플러',(100,0,25)),('부싱 블록',(135,0,20)),('허브',(185,0,15)),('캐스터',(0,233,0))])
canvas=Image.new('RGB',(2000,800),'white'); canvas.paste(im1,(0,0)); canvas.paste(im2,(1000,0)); canvas.save(f'{OUT}/Lower_Drive.png')
print('ok')
