"""PhotoBuddy R20 — 4컷 사진 합성 모듈 (디지털 QR용 + 57/58mm 감열 인화 전용)."""
import time
from PIL import Image, ImageDraw, ImageFont

CELL_W, CELL_H = 600, 450        # 칸 하나 크기 (4:3 가로형)
MARGIN, GAP, FOOTER = 36, 18, 130

LAYOUTS = {
    "strip": {"label": "세로 4컷", "cols": 1, "rows": 4},
    "grid":  {"label": "2×2 네컷", "cols": 2, "rows": 2},
}

FRAME_COLORS = {
    "white": {"label": "화이트", "bg": (255, 255, 255), "text": (30, 30, 30)},
    "black": {"label": "블랙",   "bg": (20, 20, 22),    "text": (240, 240, 240)},
    "pink":  {"label": "핑크",   "bg": (255, 214, 224), "text": (90, 40, 60)},
}

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "DejaVuSans.ttf", "arial.ttf", "Arial.ttf",
]


def center_crop(img: Image.Image, aspect: float) -> Image.Image:
    """가운데를 기준으로 원하는 가로세로 비율로 자르기."""
    w, h = img.size
    if w / h > aspect:
        new_w = round(h * aspect)
        x = (w - new_w) // 2
        return img.crop((x, 0, x + new_w, h))
    new_h = round(w / aspect)
    y = (h - new_h) // 2
    return img.crop((0, y, w, y + new_h))


def _font(size: int):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _center_text(draw, cx, y, text, font, fill):
    left, top, right, _ = draw.textbbox((0, 0), text, font=font)
    draw.text((cx - (right - left) / 2 - left, y - top), text, font=font, fill=fill)


def compose(shots, layout="strip", color="white", title="PhotoBuddy") -> Image.Image:
    """화면 표시 및 QR 다운로드용 컬러 4컷 합성 이미지 생성."""
    spec = LAYOUTS[layout]
    theme = FRAME_COLORS[color]
    cols, rows = spec["cols"], spec["rows"]
    if len(shots) != cols * rows:
        raise ValueError(f"사진 {cols * rows}장이 필요한데 {len(shots)}장 있음")

    width = MARGIN * 2 + cols * CELL_W + (cols - 1) * GAP
    height = MARGIN * 2 + rows * CELL_H + (rows - 1) * GAP + FOOTER
    sheet = Image.new("RGB", (width, height), theme["bg"])

    for i, shot in enumerate(shots):
        r, c = divmod(i, cols)
        cell = center_crop(shot, CELL_W / CELL_H).resize((CELL_W, CELL_H), Image.Resampling.LANCZOS)
        sheet.paste(cell, (MARGIN + c * (CELL_W + GAP), MARGIN + r * (CELL_H + GAP)))

    d = ImageDraw.Draw(sheet)
    fy = height - MARGIN - FOOTER + 30
    _center_text(d, width / 2, fy, title, _font(52), theme["text"])
    _center_text(d, width / 2, fy + 64, time.strftime("%Y.%m.%d"), _font(28), theme["text"])
    return sheet


def compose_for_print(shots, layout="strip", title="PhotoBuddy") -> Image.Image:
    """감열 인화기(기본 THOUSTA S1, 이전 계획 T7-US) 전용 합성 이미지 생성.

    블랙/어두운 배경을 감열지에 그대로 태우면 가열 도트가 많아져 전류가 치솟고
    (T7-US는 7.4V 과전류 >2.5A, S1은 내장 배터리 5V/1A 한도), 인쇄가 느려지고 용지가 걸릴 수
    있으므로 인화용은 항상 화이트 배경 + 얇은 테두리로 강제 치환한다.
    """
    sheet = compose(shots, layout=layout, color="white", title=title)
    d = ImageDraw.Draw(sheet)
    # 각 컷 외곽에 얇은 검정 가이드선 추가해 흰 배경에서도 깔끔하게 구분
    spec = LAYOUTS[layout]
    cols, rows = spec["cols"], spec["rows"]
    for i in range(cols * rows):
        r, c = divmod(i, cols)
        x0 = MARGIN + c * (CELL_W + GAP)
        y0 = MARGIN + r * (CELL_H + GAP)
        d.rectangle([x0, y0, x0 + CELL_W - 1, y0 + CELL_H - 1], outline=(40, 40, 40), width=3)
    return sheet
