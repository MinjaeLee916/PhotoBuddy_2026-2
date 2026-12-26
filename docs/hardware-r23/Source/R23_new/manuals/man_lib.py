"""Lego-style step manual pages (A4 landscape) with reportlab. Korean font NanumGothic."""
import os, io, numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.utils import ImageReader
FD = '/tmp/r23/fonts/'
pdfmetrics.registerFont(TTFont('NG', FD + 'NanumGothic-Regular.ttf'))
pdfmetrics.registerFont(TTFont('NGB', FD + 'NanumGothic-Bold.ttf'))
pdfmetrics.registerFont(TTFont('NGX', FD + 'NanumGothic-ExtraBold.ttf'))
PW, PH = landscape(A4)
MM = 72 / 25.4
THUMB = '/tmp/r23/data/thumbs/'
C_NEW = HexColor('#f08a24'); C_OLD = HexColor('#5a8fd6')
BADGE = {'new': ('새 출력', HexColor('#e8590c')), 'reprint': ('다시 출력', HexColor('#c92a2a')), 'old': ('R22 그대로', HexColor('#5a7fb0')),
         'again': ('한 벌 더 출력', HexColor('#c92a2a')), 'opt': ('선택', HexColor('#868e96')), 'hold': ('보류', HexColor('#868e96'))}

def fix(t):
    return str(t).replace('\u2212', '-').replace('\u2610', '\u25a1').replace('\u26a0', '!')
def wrap(text, font, size, width):
    text = fix(text)
    lines = []
    for para in text.split('\n'):
        cur = ''
        for ch in para:
            if pdfmetrics.stringWidth(cur + ch, font, size) > width and cur:
                # break at last space if possible
                k = cur.rfind(' ')
                if k > len(cur) * 0.5: lines.append(cur[:k]); cur = cur[k + 1:] + ch
                else: lines.append(cur); cur = ch
            else: cur += ch
        lines.append(cur)
    return lines

class Manual:
    def __init__(self, path, title, color, section):
        self.c = canvas.Canvas(path, pagesize=(PW, PH)); self.c.setTitle(title)
        self.col = HexColor(color); self.section = section; self.title = title
        c = self.c
        for fn in ('drawString', 'drawCentredString', 'drawRightString'):
            orig = getattr(c, fn)
            def mk(orig):
                def f(x, y, t, *a, **k): return orig(x, y, fix(t), *a, **k)
                return f
            setattr(c, fn, mk(orig))
    def save(self): self.c.save()

    # ---------------------------------------------------------- generic pieces
    def header(self, num, title, right=''):
        c = self.c
        c.setFillColor(self.col); c.rect(0, PH - 46, PW, 46, 0, 1)
        if num is not None:
            c.setFillColor(white); c.circle(36, PH - 23, 17, 0, 1)
            c.setFillColor(self.col); c.setFont('NGX', 18 if len(str(num)) < 3 else 13); c.drawCentredString(36, PH - 30, str(num))
            x = 62
        else: x = 22
        c.setFillColor(white); c.setFont('NGX', 17); c.drawString(x, PH - 30, title)
        c.setFont('NG', 9); c.drawRightString(PW - 20, PH - 28, right)
    def footer(self, legend=True):
        c = self.c
        c.setFont('NG', 7.5); c.setFillColor(HexColor('#555555'))
        if legend:
            y = 16
            c.setFillColor(C_NEW); c.rect(20, y, 9, 7, 0, 1); c.setFillColor(HexColor('#2f6fd0')); c.rect(30, y, 9, 7, 0, 1)
            c.setFillColor(HexColor('#555555')); c.drawString(43, y + 1, '이번 단계에 다는 것 (주황 = 출력물, 파랑 = 산 부품)')
            c.setFillColor(HexColor('#cfcfcf')); c.rect(250, y, 9, 7, 0, 1); c.setFillColor(HexColor('#555555')); c.drawString(263, y + 1, '이미 단 것')
            c.setFillColor(HexColor('#e2b007')); c.rect(330, y, 9, 7, 0, 1); c.setFillColor(HexColor('#555555')); c.drawString(343, y + 1, '나사 자리')
        c.drawRightString(PW - 20, 17, 'PhotoBuddy R23 · 2026-12-12')
    def image(self, img, x, y, w, h):
        """img: PIL image or path; fit inside box keeping ratio"""
        from PIL import Image
        im = Image.open(img) if isinstance(img, str) else img
        iw, ih = im.size; s = min(w / iw, h / ih)
        dw, dh = iw * s, ih * s
        self.c.drawImage(ImageReader(im), x + (w - dw) / 2, y + (h - dh) / 2, dw, dh, mask='auto')
        return dw, dh

    def panel(self, x, ytop, w, h, title, fill, stroke):
        c = self.c
        c.setFillColor(HexColor(fill)); c.setStrokeColor(HexColor(stroke)); c.setLineWidth(0.8)
        c.roundRect(x, ytop - h, w, h, 6, 1, 1)
        if title:
            c.setFillColor(HexColor('#222222')); c.setFont('NGB', 8.5); c.drawString(x + 8, ytop - 13, title)

    # ---------------------------------------------------------- bolts 1:1
    def bolt(self, x, y, kind, d, L):
        """draw bolt to real size; x,y = left of head centerline. kind: 'cap','tap','set','hex','flat'"""
        c = self.c; s = MM
        c.setStrokeColor(HexColor('#555555')); c.setLineWidth(0.5); c.setFillColor(HexColor('#c8c8c8'))
        if kind == 'set':
            c.rect(x, y - d / 2 * s, L * s, d * s, 1, 1); hx = x
            c.setFillColor(HexColor('#666666')); c.rect(x, y - d / 4 * s, 0.6 * s, d / 2 * s, 0, 1)
        else:
            hd = {2: 3.8, 2.5: 4.5, 3: 5.5, 4: 7.0, 5: 8.5, 8: 13.0}.get(d, d * 1.7); hh = {8: 5.3}.get(d, d * 0.9 if kind != 'hex' else d * 0.7)
            c.roundRect(x, y - hd / 2 * s, hh * s, hd * s, 1, 1, 1)
            hx = x + hh * s
            if kind == 'tap':
                p = c.beginPath(); p.moveTo(hx, y - d / 2 * s); p.lineTo(hx + (L - d) * s, y - d / 2 * s); p.lineTo(hx + L * s, y); p.lineTo(hx + (L - d) * s, y + d / 2 * s); p.lineTo(hx, y + d / 2 * s); p.close(); c.drawPath(p, 1, 1)
            else:
                c.rect(hx, y - d / 2 * s, L * s, d * s, 1, 1)
            c.setLineWidth(0.25)
            pitch = {2: 0.4, 2.5: 0.45, 3: 0.5, 4: 0.7, 5: 0.8, 8: 1.25}.get(d, 0.7) * 1.6
            t = 1.0
            while t < L - 0.3:
                c.line(hx + t * s, y - d / 2 * s, hx + (t + pitch * 0.5) * s, y + d / 2 * s); t += pitch
        return hx + L * s
    def nut(self, x, y, d, nylon=False):
        c = self.c; s = MM; af = {3: 5.5, 4: 7.0, 5: 8.0, 8: 13.0}.get(d, d * 1.7); R = af / np.sqrt(3) * s
        c.setFillColor(HexColor('#c8c8c8')); c.setStrokeColor(HexColor('#555555')); c.setLineWidth(0.5)
        p = c.beginPath()
        for k in range(6):
            a = np.radians(30 + 60 * k); px, py = x + R * np.cos(a), y + R * np.sin(a)
            (p.moveTo if k == 0 else p.lineTo)(px, py)
        p.close(); c.drawPath(p, 1, 1)
        c.setFillColor(white if not nylon else HexColor('#5aa0e8')); c.circle(x, y, d / 2 * s, 1, 1)
        return x + R

    # ---------------------------------------------------------- step page
    def step(self, num, total, title, img, prints=(), buys=(), hw=(), steps=(), check=None, note=None, warn=None, img_note=None):
        """prints: [(thumb, label, qty, badge)], buys: [(label, qty)], hw: [(kind, d, L, qty, label, where, nut)]"""
        c = self.c
        self.header(num, title, f'{self.section} · {num}/{total}' if total else self.section)
        X = 520; W = PW - X - 18; y = PH - 58
        # left image
        if img is not None:
            self.image(img, 16, 40 if not img_note else 70, X - 26, PH - 108 if not img_note else PH - 138)
        if img_note:
            c.setFont('NG', 8); c.setFillColor(HexColor('#444444'))
            for i, ln in enumerate(wrap(img_note, 'NG', 8, X - 40)[:3]): c.drawString(24, 58 - i * 10, ln)
        if warn:
            lines = wrap(warn, 'NGB', 8.3, W - 22)
            h = 12 + 11 * len(lines)
            self.panel(X, y, W, h, None, '#fff0f0', '#e03131')
            c.setFillColor(HexColor('#c92a2a')); c.setFont('NGB', 8.3)
            for i, ln in enumerate(lines): c.drawString(X + 9, y - 13 - i * 11, ('⚠ ' if i == 0 else '   ') + ln if False else ln)
            y -= h + 6
        if prints:
            n = len(prints); cols = 5 if n == 5 else (4 if n > 3 else n); cols = max(cols, 1)
            tw = min(68, (W - 16 - (cols - 1) * 6) / cols); rows = (n + cols - 1) // cols
            h = 20 + rows * (tw + 26)
            self.panel(X, y, W, h, '출력물', '#eef4ff', '#9ab8e8')
            for i, (th, lab, q, bd) in enumerate(prints):
                r, k = divmod(i, cols); bx = X + 8 + k * (tw + 6); by = y - 20 - r * (tw + 26) - tw
                c.setFillColor(white); c.setStrokeColor(HexColor('#cfd9ea')); c.roundRect(bx, by, tw, tw, 4, 1, 1)
                if th and os.path.exists(THUMB + th + '.png'): self.image(THUMB + th + '.png', bx + 2, by + 2, tw - 4, tw - 4)
                c.setFillColor(black); c.setFont('NGX', 11); c.drawRightString(bx + tw - 3, by + tw - 13, f'×{q}')
                if bd:
                    t, bc = BADGE[bd]; c.setFont('NGB', 6.5); bw = pdfmetrics.stringWidth(t, 'NGB', 6.5) + 6
                    c.setFillColor(bc); c.roundRect(bx + 2, by + 2, bw, 10, 2, 0, 1); c.setFillColor(white); c.drawString(bx + 5, by + 4.5, t)
                c.setFillColor(HexColor('#222222')); c.setFont('NGB', 6.6)
                ll = wrap(lab, 'NGB', 6.6, tw + 4)
                for j, ln in enumerate(ll[:3]): c.drawCentredString(bx + tw / 2, by - 8 - j * 7.5, ln)
            y -= h + 6
        if buys:
            lines = []
            for lab, q in buys: lines += [(l, q if j == 0 else '') for j, l in enumerate(wrap(lab, 'NG', 7.8, W - 60))]
            h = 20 + 10.5 * len(lines)
            self.panel(X, y, W, h, '산 부품·재료', '#f3f3f3', '#c4c4c4')
            for i, (l, q) in enumerate(lines):
                c.setFont('NG', 7.8); c.setFillColor(HexColor('#222222')); c.drawString(X + 10, y - 26 - i * 10.5, l)
                if q != '': c.setFont('NGB', 8.5); c.drawRightString(X + W - 10, y - 26 - i * 10.5, f'×{q}')
            y -= h + 6
        if hw:
            rowh = []
            for kind, d, L, q, lab, where, nut in hw: rowh.append(max(18, (({2: 3.8, 3: 5.5, 4: 7, 5: 8.5, 8: 13}.get(d, 7)) * MM) + 8))
            h = 20 + sum(rowh)
            self.panel(X, y, W, h, '나사·너트  (그림은 실제 크기 1:1, 100%로 인쇄)', '#fff8e1', '#e8c76a')
            yy = y - 20
            for (kind, d, L, q, lab, where, nut), rh in zip(hw, rowh):
                cy = yy - rh / 2
                if kind == 'nut': xe = self.nut(X + 14, cy, d, nylon=(nut == 'nylon')); xe += 4
                else:
                    xe = self.bolt(X + 10, cy, kind, d, L) + 4
                    if nut: xe = self.nut(xe + 6, cy, d, nylon=(nut == 'nylon')) + 2
                tx = max(xe + 6, X + 10 + 120 * MM / MM * 0 + 0)
                tx = min(max(xe + 6, X + 140), X + W - 110)
                c.setFillColor(black); c.setFont('NGX', 10); c.drawString(tx, cy + 1, f'×{q}')
                c.setFont('NGB', 7.8); c.drawString(tx + 24, cy + 1, lab)
                c.setFont('NG', 6.6); c.setFillColor(HexColor('#555555')); c.drawString(tx, cy - 8, where)
                yy -= rh
            y -= h + 6
        if steps:
            lines = []
            for i, st in enumerate(steps):
                ws = wrap(st, 'NG', 8, W - 30)
                for j, l in enumerate(ws): lines.append((f'{i + 1}.' if j == 0 else '', l))
            h = 20 + 10.6 * len(lines)
            self.panel(X, y, W, h, '이렇게 조립해요', '#ffffff', '#d0d0d0')
            for i, (nn, l) in enumerate(lines):
                c.setFillColor(HexColor('#222222')); c.setFont('NGB', 8); c.drawString(X + 10, y - 26 - i * 10.6, nn)
                c.setFont('NG', 8); c.drawString(X + 22, y - 26 - i * 10.6, l)
            y -= h + 6
        if note:
            lines = wrap(note, 'NG', 7.8, W - 20); h = 10 + 10 * len(lines)
            self.panel(X, y, W, h, None, '#fffbe6', '#f0c040')
            c.setFillColor(HexColor('#5c4400')); c.setFont('NG', 7.8)
            for i, l in enumerate(lines): c.drawString(X + 9, y - 13 - i * 10, l)
            y -= h + 6
        if check:
            lines = wrap('☐ 확인: ' + check, 'NGB', 8, W - 20); h = 10 + 10.5 * len(lines)
            self.panel(X, y, W, h, None, '#eaf7ea', '#8cc98c')
            c.setFillColor(HexColor('#1e5e1e')); c.setFont('NGB', 8)
            for i, l in enumerate(lines): c.drawString(X + 9, y - 13 - i * 10.5, l)
            y -= h + 6
        self.overflow = y < 28
        if self.overflow: print('  !! overflow on step', num, title, round(y))
        self.footer()
        c.showPage()

    def text_page(self, title, blocks, num=None, right='', wide=False):
        """blocks: list of ('h', text) | ('p', text) | ('ul', [..]) | ('table', header, rows, colw) | ('img', path, w, h) | ('col',) to switch column"""
        c = self.c; self.header(num, title, right or self.section)
        cols = [(24, PW / 2 - 14), (PW / 2 + 6, PW - 24)] if not wide else [(24, PW - 24)]
        ci = 0; x0, x1 = cols[0]; y = PH - 68
        def nl(dy):
            nonlocal y
            y -= dy
        for b in blocks:
            t = b[0]
            if t == 'col': ci += 1; x0, x1 = cols[ci]; y = PH - 68; continue
            w = x1 - x0
            if t == 'h':
                y -= 4; c.setFillColor(self.col); c.setFont('NGX', 11.5); c.drawString(x0, y - 10, b[1]); y -= 18
            elif t == 'p':
                c.setFillColor(HexColor('#222222')); c.setFont('NG', 8.6)
                for l in wrap(b[1], 'NG', 8.6, w): c.drawString(x0, y - 9, l); y -= 12
                y -= 3
            elif t == 'ul':
                for it in b[1]:
                    ls = wrap(it, 'NG', 8.4, w - 12)
                    c.setFillColor(HexColor('#222222')); c.setFont('NG', 8.4)
                    for j, l in enumerate(ls):
                        if j == 0: c.drawString(x0 + 2, y - 9, '•')
                        c.drawString(x0 + 12, y - 9, l); y -= 11.3
                y -= 3
            elif t == 'table':
                hdr, rows, cw = b[1], b[2], b[3]
                fs = b[4] if len(b) > 4 else 7.6
                tot = sum(cw); cw = [w * k / tot for k in cw]
                def row(cells, bold, fill):
                    nonlocal y
                    wr = [wrap(str(cl), 'NGB' if bold else 'NG', fs, cw[i] - 6) for i, cl in enumerate(cells)]
                    rh = max(len(z) for z in wr) * (fs + 2.6) + 5
                    if fill: c.setFillColor(HexColor(fill)); c.rect(x0, y - rh, w, rh, 0, 1)
                    c.setStrokeColor(HexColor('#dddddd')); c.setLineWidth(0.4); c.line(x0, y - rh, x1, y - rh)
                    xx = x0
                    for i, z in enumerate(wr):
                        c.setFillColor(HexColor('#222222')); c.setFont('NGB' if bold else 'NG', fs)
                        for j, l in enumerate(z): c.drawString(xx + 3, y - fs - 2 - j * (fs + 2.6), l)
                        xx += cw[i]
                    y -= rh
                row(hdr, True, '#eef1f5')
                for r in rows:
                    fill = None
                    if isinstance(r, tuple) and len(r) == 2 and isinstance(r[1], str) and r[1].startswith('#'): r, fill = r
                    row(r, False, fill)
                y -= 8
            elif t == 'img':
                ww, hh = self.image(b[1], x0, y - b[3], min(b[2], w), b[3]); y -= b[3] + 6
            elif t == 'sp': y -= b[1]
        self.overflow = y < 30
        if self.overflow: print('  !! overflow on text page', title, round(y))
        self.footer(legend=False); c.showPage()
