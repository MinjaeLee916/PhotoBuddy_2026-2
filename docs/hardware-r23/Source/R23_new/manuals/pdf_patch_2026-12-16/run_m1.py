import sys; sys.path.insert(0,'/tmp/work/pdf')
import pymupdf
from patch import P
src,dst=sys.argv[1:3]
d=pymupdf.open(src)
pp=P(d[8])
pp.line('R23 메모 (12/12)','R23 메모 (12/12, 12/16 정정)','b')
pp.line('핀: Ø6 강철 핀 32mm','핀: Ø6 강철 핀 32mm가 있으면 씁니다 (새로 사지 않아도 됨). 없으면 출력 핀 UM22 Ø5.9를 1개 먼저', maxw=388)
pp.line('2개를 눕혀서(0.12mm','뽑고(눕혀서 0.12mm, 채움 100%), 빡빡하면 Ø5.8, 헐거우면 Ø6.0만 더 뽑습니다.', maxw=388)
pp.line('PhotoBuddy R23 · 2026-12-12','PhotoBuddy R23 · 2026-12-12 (12/16 정정)', right=784.1)
pp.apply()
pp=P(d[12])
pp.line('R23 메모 (12/12)','R23 메모 (12/12, 12/16 정정)','b')
pp.line('Pi는 차체 3층 오른벽','Pi는 차체 3층 오른벽 위쪽(지면에서 약 1,100~1,270)에 답니다.')
pp.line('PhotoBuddy R23 · 2026-12-12','PhotoBuddy R23 · 2026-12-12 (12/16 정정)', right=784.1)
pp.apply()
d.subset_fonts(); d.save(dst, garbage=3, deflate=True); print('saved')
