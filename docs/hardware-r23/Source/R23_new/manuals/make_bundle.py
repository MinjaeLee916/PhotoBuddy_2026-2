import os, shutil, glob, json, csv, trimesh, pickle, numpy as np, zipfile
H = '/mnt/project-files/hw_r22/'; V2 = H + 'assembly_check_2026-12-12_v2/'
B = '/tmp/r23/bundle'; shutil.rmtree(B, ignore_errors=True)
HW = B + '/R23_HW/'; AS = B + '/R23_Assembly/'
def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
# docs
for f in ['README.md', 'CHANGELOG_R23.md', 'Obsolete.md']: cp('/tmp/r23/pkg/' + f, HW + f)
cp('/tmp/r23/pkg/LATEST.md', HW + 'Manual/LATEST.md')
for s, d in [('camera', 'R23_Manual_1_Camera_Lift'), ('lower', 'R23_Manual_2_Lower_Drive'), ('body', 'R23_Manual_3_Wiring_and_Body'), ('wiring', 'R23_Wiring_Diagram')]:
    cp(f'/tmp/r23/out/{s}.pdf', HW + f'Manual/{d}.pdf')
cp(H + 'bolt_fix_2026-12-08/PhotoBuddy_HW_R22/Manual/R22_볼트너트_점검_2026-12-08.md', HW + 'Manual/R22_Bolt_Nut_Check_2026-12-08.md')
cp(H + 'changelog_2026-12-12/R22_변경내역_2026-12-12.md', HW + 'Manual/Archive/R22_Changes_2026-12-12.md')
cp(H + 'purchase_check_2026-12-12/구매대조_2026-12-12.md', HW + 'Budget/Purchase_Check_2026-12-12.md')
# STL new
new = {
 'Camera_Lift/STL_New/': glob.glob(H + 'lock_pin_2026-12-12/*.stl') + [H + 'lock_pin_2026-12-12/UM22_Lock_Pin_preview.png'],
 'Lower_Drive/STL_New/': [H + 'wheel_hub_2026-12-12/' + f for f in ['LD20A_Drive_Shaft_D6.stl', 'LD20B_Wheel_Hub_Hex12.stl', 'QC-H1_Hex12_Fit_Gauge.stl', 'QC-H2_D6_Bore_Gauge.stl']]
     + [H + 'front_ext_2026-12-12/LD21L_Front_Extension_L.stl', H + 'front_ext_2026-12-12/LD21R_Front_Extension_R.stl', V2 + 'STL_Print/LD17b_rev2_BTS7960_Stand_x2.stl'],
 'Body/STL_New/': [V2 + 'STL_Print/' + f for f in ['PB19-F_Rod_Foot_L.stl', 'PB19-F_Rod_Foot_R.stl', 'PB19-T_Rod_Saddle_L.stl', 'PB19-T_Rod_Saddle_R.stl', 'PB20-M_Monitor_Cradle_Portrait.stl', 'PB20-P_Printer_Shelf.stl']]
     + [H + 'missing_cad_2026-12-12/' + f for f in ['PB16-A_Pi4_ESP32_Plate.stl', 'PB16-B_Power_Plate.stl', 'PB18-G1_Grommet_Front.stl', 'PB18-G2_Grommet_Back.stl', 'PB18-L_L_Bracket.stl', 'PB18-SW_Switch_Plate.stl', 'PB18-S_M5_Sleeve_D10x24.stl', 'PB18-W_Washer_Strip.stl']],
}
for d, fs in new.items():
    for f in fs:
        n = os.path.basename(f).replace('LD17b_rev2_BTS7960_Stand_x2', 'LD17b_rev2_BTS7960_Stand')
        cp(f, HW + d + n)
# previews (ASCII names)
prev = [(H + 'wheel_hub_2026-12-12/02_긴허브_조립.png', 'Lower_Drive/Preview/LD20_Long_Hub_Assembly.png'), (H + 'wheel_hub_2026-12-12/03_긴허브_부품.png', 'Lower_Drive/Preview/LD20_Long_Hub_Parts.png'),
        (H + 'front_ext_2026-12-12/LD21_front_extension.png', 'Lower_Drive/Preview/LD21_Front_Extension.png'), (V2 + 'Fig5_New_Parts.png', 'Body/Preview/New_Parts.png'), (V2 + 'Fig6_Rod_Mount.png', 'Body/Preview/Rod_Mount_PB19_PB20.png'),
        (H + 'missing_cad_2026-12-12/03_전장판_미리보기.png', 'Body/Preview/PB16_Electronics_Plates.png'), ('/tmp/r23/data/cut_drawing.png', 'Body/Drawings/Danpla_Cut_Drawing_R23.png')]
for s, d in prev: cp(s, HW + d)
# wiring
W = '/tmp/r23/data/wfig/R22_Wiring_2026-12-12/'
cp(W + 'PhotoBuddy_Wire_List_R22_2026-12-12.csv', HW + 'Wiring/PhotoBuddy_Wire_List_R23.csv')
cp(W + 'PhotoBuddy_Wire_List_R22_2026-12-12_removed.csv', HW + 'Wiring/PhotoBuddy_Wire_List_R23_removed.csv')
for f in ['Fig1_Power.png', 'Fig2_Signal.png', 'Fig3_Body_Route.png']: cp(W + f, HW + 'Wiring/' + f)
cp(W + 'PhotoBuddy_Wiring_R22_2026-12-12.html', HW + 'Wiring/PhotoBuddy_Wiring_2026-12-12.html')
# source
SRC = HW + 'Source/R23_new/'
for f in glob.glob(H + 'wheel_hub_2026-12-12/Source/*.py'): cp(f, SRC + 'wheel_hub/' + os.path.basename(f))
for f in glob.glob(H + 'front_ext_2026-12-12/Source/*.py'): cp(f, SRC + 'front_ext/' + os.path.basename(f))
cp(H + 'front_ext_2026-12-12/manifest_LD21.json', SRC + 'front_ext/manifest_LD21.json')
for f in glob.glob(H + 'lock_pin_2026-12-12/Source/*.py'): cp(f, SRC + 'lock_pin/' + os.path.basename(f))
for f in glob.glob(H + 'missing_cad_2026-12-12/Source/*.py'): cp(f, SRC + 'body_parts_PB16_PB18/' + os.path.basename(f))
cp(H + 'missing_cad_2026-12-12/manifest_missing_cad.json', SRC + 'body_parts_PB16_PB18/manifest_missing_cad.json')
for f in glob.glob(V2 + 'Source/*.py'): cp(f, SRC + 'assembly_check_v2/' + os.path.basename(f))
for f in glob.glob(W + 'Source/*'): cp(f, SRC + 'wiring/' + os.path.basename(f))
for f in ['zr2.py', 'shot.py', 'scene.py', 'man_lib.py', 'build_lower.py', 'build_camera.py', 'build_body.py', 'build_wiring.py', 'cutdraw.py', 'thumbs.py', 'prep.py', 'make_bundle.py']:
    cp('/tmp/r23/work/' + f, SRC + 'manuals/' + f)
# ---- print list csv + watertight check of all new STLs
rows = [('part', 'file', 'qty', 'status', 'settings')]
info = {
 'QC-H1_Hex12_Fit_Gauge': (1, 'new (first)', 'PETG 0.16, no support'), 'QC-H2_D6_Bore_Gauge': (1, 'new (first)', 'PETG 0.16, no support'),
 'LD20A_Drive_Shaft_D6': ('2 (+2 spare)', 'new', 'PETG 0.16, walls 5, infill 100%, brim 5, wide end down'), 'LD20B_Wheel_Hub_Hex12': (2, 'new', 'PETG 0.16, walls 4, infill 60%, nose down'),
 'LD21L_Front_Extension_L': (1, 'new', 'PETG 0.2, walls 4, infill 25-30% gyroid, top face down'), 'LD21R_Front_Extension_R': (1, 'new', 'same as LD21L'),
 'LD17b_rev2_BTS7960_Stand': (2, 'REPRINT (v1 wrong)', 'PETG, walls 4, infill 40%, base down'),
 'PB19-F_Rod_Foot_L': (1, 'new', 'PETG, walls 4, infill 50%'), 'PB19-F_Rod_Foot_R': (1, 'new', 'PETG, walls 4, infill 50%'),
 'PB19-T_Rod_Saddle_L': (1, 'new', 'PETG, walls 4, infill 50%, slot side down'), 'PB19-T_Rod_Saddle_R': (1, 'new', 'PETG, walls 4, infill 50%, slot side down'),
 'PB20-M_Monitor_Cradle_Portrait': (1, 'new', 'PETG, infill 15%, file orientation'), 'PB20-P_Printer_Shelf': (1, 'new', 'PETG, file orientation'),
 'PB18-W_Washer_Strip': ('~40', 'new', '0.2, walls 3, infill 20%'), 'PB18-L_L_Bracket': ('8-22', 'new', '0.2, walls 3, infill 20%'), 'PB18-S_M5_Sleeve_D10x24': ('4 (+4)', 'new', 'infill 100%'),
 'PB16-A_Pi4_ESP32_Plate': (1, 'new (optional)', '0.2, walls 3, infill 20%'), 'PB16-B_Power_Plate': (1, 'new (optional)', '0.2, walls 3, infill 20%'), 'PB18-SW_Switch_Plate': (1, 'new (optional)', ''),
 'PB18-G1_Grommet_Front': (2, 'new (optional)', ''), 'PB18-G2_Grommet_Back': (2, 'new (optional)', ''),
 'UM22_Lock_Pin_Printed_D5.8': (2, 'new (temporary)', '0.12, 100%, lying'), 'UM22_Lock_Pin_Printed_D5.9': (2, 'new (temporary)', '0.12, 100%, lying'), 'UM22_Lock_Pin_Printed_D6.0': (2, 'new (temporary)', '0.12, 100%, lying'),
}
report = {}
for f in sorted(glob.glob(HW + '**/*.stl', recursive=True)):
    n = os.path.basename(f)[:-4]; t = trimesh.load(f)
    report[n] = dict(watertight=bool(t.is_watertight), winding=bool(t.is_winding_consistent), volume_cm3=round(float(t.volume) / 1000, 2), size_mm=[round(float(v), 1) for v in t.extents], fits_P1S=bool(max(t.extents[:2]) <= 256 and t.extents[2] <= 256))
    q, st, se = info.get(n, ('?', '?', ''))
    rows.append((n, os.path.relpath(f, HW), q, st, se))
for n, q in [('LD11_Caster_Base_Bushing', 1), ('LD12_Caster_Fork_Bushing', 1), ('LD13_Caster_Wheel_D32_Bushing', 1), ('LD14_Caster_Axle_Tube', 1), ('LD18_Caster_Pivot_Tube', 1)]:
    rows.append((n + ' (front caster)', 'Lower_Drive/STL/' + n + '.stl', q, 'print ONE MORE SET (R22 file unchanged)', 'same as R22 manifest'))
with open(HW + 'PRINT_LIST_R23.csv', 'w', newline='', encoding='utf-8-sig') as fh: csv.writer(fh).writerows(rows)
json.dump(report, open(HW + 'Source/R23_new/stl_check_new_parts.json', 'w'), indent=1)
bad = {k: v for k, v in report.items() if not (v['watertight'] and v['winding'] and v['fits_P1S'])}
print('new STLs', len(report), 'bad', bad)
# ---- Assembly bundle
P = pickle.load(open('/tmp/r23/data/scene.pkl', 'rb'))
sc = trimesh.Scene()
for k, (Vv, F) in P.items():
    if k == 'LAN_cable_dummy': continue
    sc.add_geometry(trimesh.Trimesh(Vv, F, process=False), node_name=k, geom_name=k)
os.makedirs(AS, exist_ok=True); sc.export(AS + 'Robot_R23_Full_Assembly.3mf')
for f in ['Assembly_robot_coords.3mf', 'README_KO.md', 'Check_Report_KO.md', 'manifest_new_parts.json'] + [os.path.basename(x) for x in glob.glob(V2 + 'Fig*.png')]:
    cp(V2 + f, AS + 'Assembly_Check_v2/' + f.replace('_KO', ''))
for f in glob.glob(V2 + 'Check_Data/*'): cp(f, AS + 'Assembly_Check_v2/Check_Data/' + os.path.basename(f))
for f in glob.glob(V2 + 'Source/*.py'): cp(f, AS + 'Assembly_Check_v2/Source/' + os.path.basename(f))
for f, d in [('/tmp/r23/data/img_body/bcover.png', 'Renders/R23_Full_Robot.png'), ('/tmp/r23/data/img_lower/cover.png', 'Renders/R23_Lower_Drive.png'), ('/tmp/r23/data/cam_cover.png', 'Renders/R23_Camera_Lift.png'), ('/tmp/r23/data/img_body/b4.png', 'Renders/R23_Rod_Mount.png')]:
    cp(f, AS + d)
open(AS + 'README.md', 'w').write('''# PhotoBuddy R23 조립 모델 (2026-12-12)

열어서 돌려 보기만 하는 파일입니다. **출력용이 아닙니다** (출력은 HW.zip).
Bambu Studio나 Windows 3D 뷰어로 엽니다. 좌표: 로봇 기준 x 오른쪽, y 뒤쪽, z 지면에서 위 (mm).

| 파일 | 내용 |
|---|---|
| `Robot_R23_Full_Assembly.3mf` | 로봇 전체: 하단 구동부 + 철봉 마운트 + 모니터·인화기 + 단프라 차체(U홈, 납작 뒤 기둥, 뒷판 바깥) + 카메라 승강부(가볍게 줄인 모양) + 전장 부품 자리(상자 모양). 부품마다 이름이 있음 |
| `Camera_Lift_Assembly_q100.3mf` | 카메라 승강부 원본 조립 (R22 12/8 판 그대로, 높이 100mm) |
| `Assembly_Check_v2/` | 12/12 조립 확인 2판: 간섭·틈·볼트 길이 검사 결과(Check_Report.md, Check_Data/*.json), 그림 Fig1~6, 검사 코드 |
| `Renders/` | 전체·하단·승강부·철봉 마운트 그림 |

R22의 `Lower_Drive_Assembly.3mf`는 옛 축(M8, LD07~LD10) 구조라 넣지 않았습니다.

검사 결과 요약: 출력물끼리 부딪히는 곳 없음, 볼트 구멍 모두 일직선. 부딪히는 3곳은 모두 단프라 쪽이고 R23 재단도에 반영(옆판 U홈 24×26, 뒤 1층 기둥 40×12, 뒷판 데크 바깥).
''')
# ---- zip the bundle (ASCII names)
zpath = '/mnt/project-files/hw_r23/R23_build_bundle.zip'; os.makedirs(os.path.dirname(zpath), exist_ok=True)
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, fs in os.walk(B):
        for f in fs:
            p = os.path.join(root, f); a = os.path.relpath(p, B)
            assert all(ord(ch) < 128 for ch in a), a
            z.write(p, a)
print('bundle', os.path.getsize(zpath) / 1e6, 'MB')
