import sys; sys.path.insert(0,'/tmp/work/pdf')
import pymupdf
from patch import P, bgcolor
src,dst,cut=sys.argv[1:4]
d=pymupdf.open(src)
TAG='PhotoBuddy R23 · 2026-12-12 (12/16 정정)'
def footer(pp):
    pp.line('PhotoBuddy R23 · 2026-12-12', TAG, 'r', right=821.9)
# cover
pp=P(d[0]); pp.line('2026-12-12','2026-12-12 · 12/16 정정','r', right=821.9)
pp.text(477,432,'12/16 정정 (오류 점검)','b',9,(0.79,0.16,0.16))
pp.text(477,446,'• 2단계: L브래킷 4개, LD21의 새 브래킷 구멍(벽에서 18.5mm)에 묶음. 데크에는 안 묶음.','r',8,(0.79,0.16,0.16),maxw=345)
pp.text(477,458,'• 6단계: PB20-M 위 끝은 L브래킷 대신 케이블타이 2개.','r',8,(0.79,0.16,0.16),maxw=345)
pp.text(477,470,'• 1단계 재단도: 앞판 모니터 구멍을 16mm 위로, 3층 윗판에 케이블타이 구멍 2개.','r',8,(0.79,0.16,0.16),maxw=345)
pp.apply()
# parts list
pp=P(d[1])
pp.line('필요한 만큼','4 (+1)'); pp.line('벽·바닥·받침판 위 끝','옆판·앞판 아래 → LD21')
pp.line('M4 볼트·너트 약 80세트','M4 볼트·너트 약 65세트, M5×60 4 + 너트, 케이블타이(200mm 이상 2 포함), 폼 양면테이프', maxw=380)
footer(pp); pp.apply()
# step 1 cut drawing image
pg=d[2]; xs=[im[0] for im in pg.get_images(full=True)]; assert len(xs)==1, xs
pg.replace_image(xs[0], filename=cut)
pp=P(pg); footer(pp); pp.apply()
# step 2
pp=P(d[3])
pp.line('×8','×4','x')
pp.line('×32 M4×20 + 너트','×16 M4×20 + 너트','x')
pp.line('L브래킷 → LD21·데크 16','L브래킷 → LD21 8, 단프라 ↔ L브래킷(와셔띠) 8')
pp.line('3. L브래킷으로 옆판·앞판 아래를','3. L브래킷 4개로 옆판·앞판 아래를 LD21 브래킷 구멍에 묶습니다', 'b', maxw=270)
pp.line('묶습니다.','(12/16 추가 구멍, 벽에서 18.5mm). 데크에는 묶지 않습니다.', maxw=258)
footer(pp); pp.apply()
# step 4
pp=P(d[5])
pp.line('5. PB20-M 위쪽 앞면 육각 홈','5. PB20-M 위 끝 구멍 2개는 6단계에서 케이블타이로 묶습니다', 'b', maxw=275)
pp.line('(6단계용, 모니터를 붙이면 못 넣음).','(볼트·너트 없음, 앞면 육각 홈은 비워 둠).')
pp.line('PB20-M 위 끝은 6단계에서','PB20-M 위 끝은 6단계에서 3층 바닥(선반 박스) 앞 가장자리에 케이블타이 2개로 묶습니다.', maxw=280)
pp.line('□ 확인: 받침판과 선반이','□ 확인: 받침판·선반이 흔들리지 않습니다 (받침판은 12° 기울고, 선반 윗면은 수평).', 'b', maxw=280)
footer(pp); pp.apply()
# step 6
pg=d[7]; pp=P(pg)
bgp=bgcolor(pg, pymupdf.Rect(600,100,700,140))
pp.cover((527,77,702,160), bgp)
pp.text(532,100,'출력물 없음', 'b', 8.5)
pp.text(532,112,'(12/16 정정: L브래킷이 닿지 않아 케이블타이로 바꿈)', 'r', 7.2)
bgy=bgcolor(pg, pymupdf.Rect(560,300,650,306))
pp.cover((527,243.5,842,300), bgy)
pp.text(532,262,'볼트·너트 없음', 'x', 10, (0,0,0))
pp.text(532,278,'×2  케이블타이 (길이 200mm 이상, 폭 4.5mm 이하)', 'x', 8.5, (0,0,0))
pp.text(532,290,'PB20-M 위 끝 → 선반 박스 윗판 앞 가장자리 (L브래킷은 닿지 않음)', 'r', 7.0, (0.33,0.33,0.33))
pp.line('2. 모니터 받침판 PB20-M 위 끝 구멍 2개를','2. PB20-M 위 끝 구멍 2개에 케이블타이를 넣고, 선반 박스 윗판 앞', 'b', maxw=275)
pp.line('묶습니다. 받침판 쪽은 뒤에서','가장자리 Ø5 구멍 2개(재단도, 앞에서 10mm)로 넣어 박스 앞 틈으로 빼서', maxw=265)
pp.line('와셔띠.','묶습니다. 받침판이 앞으로 기울지 않게 당겨 조입니다.', maxw=265)
footer(pp); pp.apply()
d.subset_fonts(); d.save(dst, garbage=3, deflate=True); print('saved', dst)
