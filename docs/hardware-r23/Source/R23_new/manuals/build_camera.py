import sys, os
sys.path.insert(0, '/tmp/r23/work')
from shot import shot
from man_lib import Manual, PW, PH, wrap
import pymupdf
OUT = sys.argv[1]; TMP = '/tmp/r23/data/cam_front.pdf'
LIFT = ['lift_']
p = '/tmp/r23/data/cam_cover.png'
if not os.path.exists(p): shot(now_print=['lift_'], elev=18, azim=-58, W=900, H=1100).save(p)
M = Manual(TMP, 'PhotoBuddy R23 조립 설명서 - 카메라 이동부', '#2f77d0', '카메라 이동부')
c = M.c
M.header(None, 'PhotoBuddy R23 조립 설명서 · 카메라 이동부 (승강부)', '2026-12-12')
M.image(p, 30, 40, 430, 500)
x = 500; y = PH - 100
c.setFillColorRGB(0.1, 0.1, 0.1)
c.setFont('NGX', 22); c.drawString(x, y, '카메라 이동부 11단계'); y -= 30
for t, b in [('레고처럼 한 장에 한 단계입니다. 단계 그림과 나사 길이는 R22(12/8 볼트 점검판)와 같고, 12/12에 바뀐 점은 노란 "R23 메모" 칸에 적었습니다.', 0),
             ('색 있는 부품 = 이번 단계에 다는 부품, 회색 = 이미 단 부품. 나사 그림은 실제 크기(1:1)입니다. "실제 크기 / 100%"로 인쇄하세요.', 0),
             ('', 0), ('R23에서 달라진 점', 1),
             ('• 출력물 설계는 바뀌지 않았습니다. R22 U0~U8 출력판 그대로 (UM01·UM02는 12/8 너트 홈 수정판).', 0),
             ('• 잠금 핀: 강철 핀이 없으면 출력 핀 UM22 (새 출력, 7단계).', 0),
             ('• 캐리지 부시 UM07이 헐거우면 접착제 점 2~3개 또는 테이프 (2단계).', 0),
             ('• 봉 윤활: PTFE 건식 스프레이 (WD-40은 쓰지 않음).', 0),
             ('• 서보 전원: 승강·잠금 = TS-A (XL4015 #1), 팬·틸트 = TS-B (XL4015 #2). 신호 핀은 그대로 (13·14·26·27).', 0),
             ('• 카메라 선: 60cm FFC 하나 (11단계).', 0),
             ('• 다 만든 승강부는 차체 3층 바닥에 M5 4개로 고정합니다 (결선 및 차체 조립 설명서).', 0),
             ('', 0), ('먼저 할 것', 1),
             ('공차 쿠폰(U0 판: QC-U1 봉 부시, QC-U2 서보, QC-U4 카메라 구멍)을 먼저 뽑아 봉·부시·서보가 맞는지 봅니다.', 0),
             ('공구: 육각 렌치 2.5mm(M3)·3mm(M4)·4mm(M5), 십자 드라이버, Ø1.5 드릴(서보 혼), 중강도 나사고정제, PTFE 스프레이.', 0)]:
    f = 'NGB' if b else 'NG'
    for l in wrap(t, f, 9.3, PW - x - 30): c.setFont(f, 9.3); c.drawString(x, y, l); y -= 13.5
M.footer(legend=False); c.showPage()
M.save()
old = pymupdf.open('/mnt/project-files/hw_r22/PhotoBuddy_R22_조립설명서_2026-12-08_볼트점검.pdf')
doc = pymupdf.open(TMP)
doc.insert_pdf(old, from_page=2, to_page=13)
FONT = '/tmp/r23/fonts/NanumGothic-Regular.ttf'; FONTB = '/tmp/r23/fonts/NanumGothic-Bold.ttf'
notes = {
 2: '부시(UM07)가 캐리지 구멍에서 빠지면: 부시 바깥면에 젤 순간접착제나 5분 에폭시를 점 2~3개, 또는 테이프를 한 바퀴 감아 끼웁니다. 다시 뽑지 않아도 됩니다.\n봉 윤활은 PTFE(테프론) 건식 스프레이(없으면 실리콘 스프레이). WD-40은 쓰지 않습니다. 그래도 뻑뻑하면 봉 클램프를 풀었다 다시 조여 두 봉을 평행하게 맞춥니다.',
 7: '핀: Ø6 강철 핀 32mm (또는 M6 볼트 민무늬부를 32mm로 자름). 없으면 출력 핀 UM22를 씁니다: Ø5.8·5.9·6.0 각 2개를 눕혀서(0.12mm, 채움 100%) 뽑고, UM11에 손으로 꽉 들어가는 굵기를 고릅니다.\n잠금 서보 신호는 GPIO14 그대로, 전원은 TS-A(XL4015 #1). 복귀 스프링이 없으니 전원은 LOCK=1을 확인한 뒤 끕니다.',
 11: '카메라 선은 60cm FFC 하나로 카메라와 Pi CAMERA 단자를 바로 잇습니다. 은색 접점은 Pi 쪽에서 HDMI 방향, 카메라 쪽에서 기판 방향을 봅니다.\nPi는 차체 3층 오른벽 위쪽(바닥에서 약 1,070~1,240)에 답니다.',
}
for step, txt in notes.items():
    pg = doc[1 + step]   # page 0 cover, 1 = parts list, 2 = step1
    pg.insert_font(fontname='ng', fontfile=FONT); pg.insert_font(fontname='ngb', fontfile=FONTB)
    r = pymupdf.Rect(520, PH - 30 - 118, PW - 18, PH - 30) if step != 7 else pymupdf.Rect(20, PH - 36 - 84, 430, PH - 36)
    pg.draw_rect(r, color=(0.94, 0.75, 0.25), fill=(1, 0.98, 0.9), width=0.8, radius=0.04)
    pg.insert_text((r.x0 + 9, r.y0 + 14), 'R23 메모 (12/12)', fontname='ngb', fontsize=8.5, color=(0.36, 0.27, 0))
    rc = pg.insert_textbox(pymupdf.Rect(r.x0 + 9, r.y0 + 20, r.x1 - 8, r.y1 - 4), txt, fontname='ng', fontsize=7.8, color=(0.25, 0.2, 0), lineheight=1.35)
    if rc < 0: print('overflow note', step, rc)
for i in range(1, doc.page_count):   # page label R22 -> keep, add small R23 tag
    pg = doc[i]; pg.insert_font(fontname='ng', fontfile=FONT)
    pg.insert_text((PW - 150, PH - 8), 'PhotoBuddy R23 · 2026-12-12', fontname='ng', fontsize=6.5, color=(0.4, 0.4, 0.4))
doc.set_metadata({'title': 'PhotoBuddy R23 조립 설명서 - 카메라 이동부'})
doc.save(OUT, garbage=3, deflate=True); print('saved', doc.page_count)
