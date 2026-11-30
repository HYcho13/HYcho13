# -*- coding: utf-8 -*-
"""미니룸 / 미니미 픽셀아트 렌더러 (Pillow 필요).

방을 218x113 크기의 진짜 픽셀 캔버스에 그린 뒤 2배로 키워서
도트 느낌이 살아있는 PNG 로 만듭니다.
"""
import math
from PIL import Image, ImageDraw

LW, LH = 218, 113          # 픽셀 캔버스 크기 (화면에서는 2배)
SCALE = 2
U = 10                     # 바닥 한 칸 = 가로 20px, 세로 10px (2:1 아이소)
X0, Y0 = 109, 60           # 방 안쪽 바닥 모서리
N, WH = 10, 52             # 방 크기, 벽 높이


def P(i, j, k=0.0):
    return (X0 + (i - j) * U, Y0 + (i + j) * U / 2 - k)


def screen(i, j, k=0.0):
    """미니룸 박스 기준 화면 좌표 (2배 확대 후)"""
    x, y = P(i, j, k)
    return x * SCALE, y * SCALE


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[n:n + 2], 16) for n in (0, 2, 4))


def shade(c, f):
    c = rgb(c) if isinstance(c, str) else c
    if f >= 1:
        return tuple(min(255, int(v + (255 - v) * (f - 1))) for v in c[:3])
    return tuple(int(v * f) for v in c[:3])


# ═══════════════ 미니미 스프라이트 ═══════════════
MINIMI = [
    "......oooooooo......",
    "....ooHHHHHHHHoo.oo.",
    "...oHHhhHHHHHHHHoRRo",
    "..oHhhHHHHHHHHHHHoRo",
    "..oHhHHHHHHHHHHHHHo.",
    ".oHHHHHHHHHHHHHHHHo.",
    ".oHHHdHHHHHHHdHHHHo.",
    ".oHHdSSdHHHHdSSSdHHo",
    ".oHdSSSSSdHdSSSSSdHo",
    ".oHSSSSSSSSSSSSSSSHo",
    ".oHSSSEwSSSSSEwSSSHo",
    ".oHSSSEESSSSSEESSSHo",
    ".oHSSSEESSSSSEESSSHo",
    ".oHSPPSSSSSSSSSPPSHo",
    ".oHSSSSSSMMSSSSSSSHo",
    ".oHHSSSSSSSSSSSSSHHo",
    ".oHHHssSSSSSSSssHHHo",
    "..oHHHooSSSSSooHHHo.",
    "..oHHoCCCTTTCCCoHHo.",
    "..ooCCCCTRRTCCCCoo..",
    "..oCCcCCTTTTCCcCCo..",
    ".oCCcCCCTTTTCCCcCCo.",
    ".oSoCCCCTTTTCCCCoSo.",
    ".ooooJJJJJJJJJJoooo.",
    "....oJJJJjjJJJJo....",
    "....oJJJJooJJJJo....",
    ".....oSSo..oSSo.....",
    "....oFFFo..oFFFo....",
]
MPAL = {
    "o": "#4a2e2a", "H": "#8a5136", "h": "#b07450", "d": "#6a3a26", "S": "#ffe6d2", "s": "#f5c6ab",
    "E": "#3a2420", "w": "#ffffff", "P": "#ffadb9", "M": "#d9575f", "C": "#ffd3e0", "c": "#efaac0",
    "T": "#ffffff", "R": "#ff6f91", "J": "#6b8cc9", "j": "#56739f", "F": "#8a5a44",
}


def sprite_rects(x0, y0, px, rows=MINIMI, pal=MPAL):
    """SVG <rect> 문자열 (왼쪽 프로필용)"""
    g = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                g.append(f'<rect x="{x0 + c * px}" y="{y0 + r * px}" width="{px}" height="{px}" fill="{pal[ch]}"/>')
    return '<g shape-rendering="crispEdges">' + "".join(g) + "</g>"


def blit(img, rows, pal, x0, y0):
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x0 + c, y0 + r), rgb(pal[ch]) + (255,))


CAT = [
    ".o...o.....",
    "oGo.oGo....",
    "oGGoGGo....",
    "oGkGkGoooo.",
    "oGGpGGGGGGo",
    ".oGGGGGGGGo",
    "..ooooooooo",
]
CPAL = {"o": "#5a4a46", "G": "#fff7ef", "k": "#3a2a26", "p": "#ff9fb0"}

STAR = ["..y..", ".yYy.", "yYYYy", ".yYy.", "y...y"]
SPAL = {"y": "#c98a16", "Y": "#ffd34d"}


# ═══════════════ 그리기 도구 ═══════════════
class Room:
    def __init__(self):
        self.img = Image.new("RGBA", (LW, LH), rgb("#fdf1f4") + (255,))
        self.d = ImageDraw.Draw(self.img)

    def poly(self, pts, fill, outline=None):
        pts = [(round(x), round(y)) for x, y in pts]
        self.d.polygon(pts, fill=rgb(fill) if isinstance(fill, str) else fill,
                       outline=(rgb(outline) if isinstance(outline, str) else outline) if outline else None)

    def line(self, a, b, col, w=1):
        self.d.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))],
                    fill=rgb(col) if isinstance(col, str) else col, width=w)

    def px(self, x, y, col):
        x, y = round(x), round(y)
        if 0 <= x < LW and 0 <= y < LH:
            self.img.putpixel((x, y), (rgb(col) if isinstance(col, str) else col) + (255,))

    def mask(self, pts):
        m = Image.new("L", (LW, LH), 0)
        ImageDraw.Draw(m).polygon([(round(x), round(y)) for x, y in pts], fill=255)
        return m

    def pattern(self, pts, fn):
        m = self.mask(pts)
        mp = m.load()
        ip = self.img.load()
        for y in range(LH):
            for x in range(LW):
                if mp[x, y]:
                    c = fn(x, y)
                    if c:
                        ip[x, y] = rgb(c) + (255,)

    def shadow(self, pts, a=55):
        layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon([(round(x), round(y)) for x, y in pts], fill=(120, 70, 60, a))
        self.img.alpha_composite(layer)

    # 아이소 상자: 윗면 밝게, 왼쪽면 기본, 오른쪽면 어둡게 + 외곽선
    def box(self, i, j, k, di, dj, dk, col, top=None, left=None, right=None, edge=True):
        ol = shade(col, .62)
        L = left or col
        R = right or shade(col, .84)
        T = top or shade(col, 1.18)
        self.poly([P(i, j + dj, k), P(i + di, j + dj, k), P(i + di, j + dj, k + dk), P(i, j + dj, k + dk)], L, ol)
        self.poly([P(i + di, j, k), P(i + di, j + dj, k), P(i + di, j + dj, k + dk), P(i + di, j, k + dk)], R, ol)
        self.poly([P(i, j, k + dk), P(i + di, j, k + dk), P(i + di, j + dj, k + dk), P(i, j + dj, k + dk)], T, ol)
        if edge and dk > 2:  # 앞 모서리 하이라이트
            self.line(P(i + di, j + dj, k + dk - 1), P(i + di, j + dj, k + 1), shade(col, 1.25))

    def face_j(self, j, i0, i1, k0, k1, col, ol=None):   # j=상수 면 (왼쪽 아래를 봄)
        self.poly([P(i0, j, k0), P(i1, j, k0), P(i1, j, k1), P(i0, j, k1)], col, ol)

    def face_i(self, i, j0, j1, k0, k1, col, ol=None):   # i=상수 면 (오른쪽 아래를 봄)
        self.poly([P(i, j0, k0), P(i, j1, k0), P(i, j1, k1), P(i, j0, k1)], col, ol)

    def iso_ellipse(self, ci, cj, r, k, col, ol=None, n=40):
        pts = [P(ci + r * math.cos(t), cj + r * math.sin(t), k) for t in [2 * math.pi * q / n for q in range(n)]]
        self.poly(pts, col, ol)


LEVEL = ["#f3e3e8", "#ffc2d1", "#ff8fab", "#fb6f92", "#d63a64"]


def level(c, mx):
    return 0 if c <= 0 else min(4, 1 + int(3 * c / max(mx, 1)))


# ═══════════════ 방 그리기 ═══════════════
def draw_room(d, show_minimi=True):
    """d: 활동 데이터. PIL Image (2배 확대) 반환"""
    R = Room()
    hour = d["now"].hour

    # ── 벽 ──
    right_wall = [P(0, 0, 0), P(N, 0, 0), P(N, 0, WH), P(0, 0, WH)]
    left_wall = [P(0, 0, 0), P(0, N, 0), P(0, N, WH), P(0, 0, WH)]
    R.poly(right_wall, "#cfe2f1")
    R.poly(left_wall, "#f8dce5")
    # 벽지 무늬: 오른쪽은 줄무늬+작은 별, 왼쪽은 하트 도트
    R.pattern(right_wall, lambda x, y: "#bcd5ea" if x % 8 in (0, 1) else ("#ffffff" if x % 8 == 4 and (y - x // 2) % 10 == 0 else None))
    R.pattern(left_wall, lambda x, y: "#fbe9ef" if x % 8 in (0, 1) else ("#f4a9bf" if x % 8 == 5 and (y + x // 2) % 10 == 0 else None))
    # 걸레받이, 몰딩
    R.face_j(0.02, 0, N, 0, 4, "#ffffff")
    R.face_i(0.02, 0, N, 0, 4, "#ffffff")
    R.line(P(0, 0, 4), P(N, 0, 4), "#b4cde2")
    R.line(P(0, 0, 4), P(0, N, 4), "#ecbccb")
    R.face_j(0.02, 0, N, WH - 3, WH, "#ffffff")
    R.face_i(0.02, 0, N, WH - 3, WH, "#ffffff")
    R.line(P(0, 0, 0), P(0, 0, WH), "#c4b2c4")
    # 벽 윗면 두께
    R.poly([P(0, 0, WH), P(N, 0, WH), P(N, -0.4, WH), P(-0.4, -0.4, WH), P(-0.4, N, WH), P(0, N, WH)], "#fffaf7", "#d8c8cc")

    # ── 창문 (시간대별 하늘) ──
    if 6 <= hour < 17:
        sky = ["#8fd0ff", "#a9dcff", "#c9ebff"]
    elif 17 <= hour < 20:
        sky = ["#ff9a7a", "#ffb98a", "#ffdca8"]
    else:
        sky = ["#1f2b55", "#2b3a67", "#3d4f86"]
    R.face_j(0.01, 1.2, 4.6, 17, 47, "#ffffff", "#9aa8ba")
    for n, (k0, k1) in enumerate([(35, 45), (27, 35), (19, 27)]):
        R.face_j(0.02, 1.4, 4.4, k0, k1, sky[n])
    if 6 <= hour < 17:  # 구름
        for (ci, ck) in [(2.1, 38), (3.4, 30)]:
            cx, cy = P(ci, 0, ck)
            R.d.ellipse([cx - 5, cy - 2, cx + 5, cy + 2], fill=(255, 255, 255))
            R.d.ellipse([cx - 1, cy - 4, cx + 5, cy], fill=(255, 255, 255))
    elif 17 <= hour < 20:
        cx, cy = P(3.6, 0, 23)
        R.d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=rgb("#ff7a59"))
    else:
        cx, cy = P(3.7, 0, 40)
        R.d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=rgb("#fff6c2"))
        R.d.ellipse([cx - 1, cy - 4, cx + 4, cy + 1], fill=rgb(sky[0]))
        for (si, sk) in [(1.7, 42), (2.4, 30), (3.1, 37), (1.9, 23), (4.1, 26)]:
            R.px(*P(si, 0.02, sk), "#ffffff")
    R.line(P(2.9, 0.02, 19), P(2.9, 0.02, 45), "#9aa8ba")
    R.line(P(1.4, 0.02, 32), P(4.4, 0.02, 32), "#9aa8ba")
    R.poly([P(1.0, 0.0, 16), P(4.8, 0.0, 16), P(4.8, 0.5, 15), P(1.0, 0.5, 15)], "#ffffff", "#9aa8ba")  # 창틀 받침
    # 커튼 (주름)
    for (a, b) in [(0.7, 1.7), (4.1, 5.1)]:
        R.face_j(0.06, a, b, 12, 49, "#ffd1dc", "#e999b0")
        ii = a + 0.25
        while ii < b - 0.1:
            R.line(P(ii, 0.06, 13), P(ii, 0.06, 48), "#f5b2c5")
            ii += 0.3
        R.face_j(0.07, a - 0.05, b + 0.05, 30, 32, "#ff8fab")  # 끈
    R.face_j(0.08, 0.6, 5.2, 47, 51, "#ffb3c7", "#e999b0")  # 커튼 상단
    # 전구 가랜드
    pts = []
    i = 5.6
    while i <= 9.8:
        sag = 2.2 * abs(math.sin(math.pi * (i - 5.6) / 1.4))
        pts.append(P(i, 0.03, WH - 6 - sag))
        i += 0.1
    for a, b in zip(pts, pts[1:]):
        R.line(a, b, "#7a8a6a")
    for n, p in enumerate(pts[::5]):
        R.px(p[0], p[1] + 1, ["#ffd34d", "#ff8fab", "#8fd0ff", "#9be89b"][n % 4])
        R.px(p[0], p[1] + 2, ["#ffd34d", "#ff8fab", "#8fd0ff", "#9be89b"][n % 4])

    # ── 포스터: 가장 많이 쓴 언어 ──
    lcol = (d["top_lang"] or ("", "#e8695f"))[1]
    R.face_j(0.02, 8.0, 9.8, 18, 40, "#fffbe8", "#b98d62")
    R.face_j(0.03, 8.2, 9.6, 27, 38, lcol)
    R.face_j(0.03, 8.2, 9.6, 20, 25, "#ffffff")

    # ── 잔디 달력 (최근 12주) ──
    rec = d["recent"][-84:]
    mx = max(rec) if rec else 1
    R.face_i(0.02, 3.2, 8.1, 19, 48, "#ffffff", "#b98d62")
    R.face_i(0.03, 3.2, 8.1, 43, 48, "#ff8fab")
    for n in range(6):
        R.px(*P(0.03, 3.6 + n * 0.8, 47), "#ffffff")
    for n, c in enumerate(rec):
        col, row = n // 7, n % 7
        x, y = P(0.03, 3.5 + col * 0.38, 40 - row * 3)
        for dx in (0, -1, -2):
            R.px(x + dx, y - dx / 2, LEVEL[level(c, mx)])
            R.px(x + dx, y - dx / 2 + 1, LEVEL[level(c, mx)])
    # 시계
    cx, cy = P(0.02, 9.0, 36)
    R.d.ellipse([cx - 4, cy - 5, cx + 4, cy + 5], fill=(255, 255, 255), outline=rgb("#8a6b55"))
    R.line((cx, cy), (cx, cy - 3), "#555555")
    R.line((cx, cy), (cx + 2, cy + 1), "#555555")

    # ── 바닥 (나무 마루) ──
    floor = [P(0, 0), P(N, 0), P(N, N), P(0, N)]
    R.poly(floor, "#ecc9a3")
    for n in range(1, N * 2):
        j = n / 2
        R.line(P(0, j), P(N, j), "#d9ad84")
    for n in range(N * 2):
        j = n / 2
        for i in [(1.3 + n * 2.7) % N, (6.1 + n * 1.9) % N]:
            R.line(P(i, j), P(i, j + 0.5), "#d9ad84")
    R.pattern(floor, lambda x, y: "#f3d5b3" if (x * 7 + y * 13) % 53 == 0 else None)

    # ── 러그 ──
    R.iso_ellipse(5.3, 5.6, 2.5, 0, "#ffb3c7", "#f08aa8")
    R.iso_ellipse(5.3, 5.6, 2.0, 0, "#ffc6d5")
    for t in range(0, 360, 20):
        x, y = P(5.3 + 2.25 * math.cos(math.radians(t)), 5.6 + 2.25 * math.sin(math.radians(t)))
        R.px(x, y, "#ffffff")
    for (ci, cj) in [(4.6, 5.2), (6.0, 6.2), (5.6, 4.6), (4.8, 6.6)]:
        x, y = P(ci, cj)
        for dx, dy in [(-1, 0), (1, 0), (-2, -1), (-1, -1), (1, -1), (2, -1), (0, 1)]:
            R.px(x + dx, y + dy, "#ff8fab")
        R.px(x, y, "#ff8fab")

    # ── 그림자 ──
    R.shadow([P(0, 0.6), P(1.6, 0.6), P(1.6, 3.4), P(0, 3.4)])
    R.shadow([P(4.9, 0.2), P(8.6, 0.2), P(8.6, 2.4), P(4.9, 2.4)], 40)
    R.shadow([P(0.2, 4.6), P(3.5, 4.6), P(3.5, 9.5), P(0.2, 9.5)])

    # ── 책장: 레포 수 = 책, 위에 스타 ──
    wood = "#c8935f"
    R.box(0, 0.6, 0, 1.2, 2.4, 42, wood)
    R.face_i(1.21, 0.75, 2.85, 2, 40, "#7d4f2c")
    books = d["book_colors"][:24]
    for s in range(3):
        k0 = 28 - s * 13
        R.face_i(1.22, 0.75, 2.85, k0 - 1, k0, shade(wood, 1.1))
        jj = 0.85
        for b, col in enumerate(books[s * 8:(s + 1) * 8]):
            w = 0.2 + (b % 3 == 1) * 0.05
            h = 9 + (b * 5) % 3
            R.face_i(1.23, jj, jj + w, k0, k0 + h, col, shade(col, .65))
            R.line(P(1.23, jj + 0.1, k0 + h - 2), P(1.23, jj + 0.1, k0 + 2), shade(col, 1.3))
            jj += w + 0.03
    if not books:
        x, y = P(1.23, 1.6, 31)
        R.line((x - 3, y), (x + 3, y - 3), "#a8774c")
    for n in range(min(d["stars"], 4)):
        x, y = P(0.6, 1.0 + n * 0.55, 42)
        blit(R.img, STAR, SPAL, int(x) - 2, int(y) - 5)

    # ── 책상, 컴퓨터 ──
    desk = "#f2dcbc"
    for (ii, jj) in [(5.0, 1.8), (8.0, 1.8), (5.0, 0.3), (8.0, 0.3)]:
        R.box(ii, jj, 0, .2, .2, 18, "#d9b48a", edge=False)
    R.box(4.9, 0.2, 18, 3.4, 1.9, 2, desk)
    R.box(7.0, 0.3, 4, 1.2, 1.6, 10, "#ead1ad")  # 서랍
    R.face_j(1.91, 7.3, 7.9, 8, 9, "#b98d62")
    # 모니터
    R.box(6.2, 0.5, 20, .9, .5, 1, "#8d97a6", edge=False)
    R.box(6.55, 0.6, 21, .2, .2, 4, "#8d97a6", edge=False)
    R.box(5.5, 0.55, 25, 2.4, .25, 16, "#5b6575")
    R.face_j(0.81, 5.65, 7.75, 26.5, 39.5, "#1d2433")
    for n, (a, b, c) in enumerate([(5.8, 6.9, "#7ee787"), (6.0, 7.4, "#79c0ff"), (6.0, 6.8, "#ffa657"), (5.8, 6.5, "#d2a8ff")]):
        k = 37 - n * 2.6
        R.line(P(a, 0.82, k), P(b, 0.82, k), c if n < d["today"] else "#3a4352")
    # 키보드, 마우스, 머그컵, 스탠드
    R.box(5.9, 1.1, 20, 1.5, .45, 1, "#f4f4f4", edge=False)
    R.box(7.55, 1.2, 20, .2, .3, 1, "#ffffff", edge=False)
    R.box(7.85, 1.2, 20, .3, .3, 4, "#ffffff", left="#ffd1dc")
    R.box(5.05, 0.35, 20, .4, .4, 1, "#ffb3c7", edge=False)
    R.line(P(5.25, .55, 21), P(5.25, .55, 31), "#e98fa9")
    R.line(P(5.25, .55, 31), P(5.6, .9, 30), "#e98fa9")
    R.box(5.45, .8, 26, .45, .45, 4, "#ffb3c7")
    # 의자
    R.box(6.1, 2.75, 0, .15, .15, 9, "#9097a0", edge=False)
    R.box(5.6, 2.3, 9, 1.2, 1.1, 3, "#ffb3c7")
    R.box(5.6, 3.3, 12, 1.2, .2, 13, "#ffb3c7")

    # ── 화분: 연속 기여일수만큼 자람 ──
    st = d["streak"]
    stage = 0 if st == 0 else 1 if st < 3 else 2 if st < 7 else 3
    R.box(8.9, 0.25, 0, .8, .8, 7, "#c98b5a")
    R.poly([P(8.95, .3, 7), P(9.65, .3, 7), P(9.65, 1.0, 7), P(8.95, 1.0, 7)], "#6b4a33")
    bx, by = P(9.3, .65, 7)
    h = [3, 8, 14, 19][stage]
    R.line((bx, by), (bx, by - h), "#3f8a45")
    leaves = [[(-1, 2)], [(-1, 4), (1, 7)], [(-1, 5), (1, 9), (-1, 12)], [(-1, 5), (1, 9), (-1, 13), (1, 16)]][stage]
    for side, yy in leaves:
        lx = bx + side * 3
        R.d.ellipse([lx - 3, by - yy - 1, lx + 3, by - yy + 2], fill=rgb("#6cbf6a"), outline=rgb("#3f8a45"))
    if stage == 3:
        fx, fy = bx, by - h - 2
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            R.d.ellipse([fx + dx - 1, fy + dy - 1, fx + dx + 1, fy + dy + 1], fill=rgb("#ff8fab"))
        R.px(fx, fy, "#ffd34d")

    # ── 침대 ──
    frame = "#ecd2ad"
    R.box(0.2, 4.6, 0, 3.0, .35, 24, frame)                    # 헤드보드
    R.face_j(4.96, 0.5, 2.9, 15, 21, shade(frame, .9))
    R.box(0.2, 4.95, 0, 3.0, 4.3, 7, frame)
    R.box(0.25, 5.0, 7, 2.9, 4.2, 4, "#ffffff", left="#f3eef4", right="#e9e2ec")
    R.box(0.6, 5.15, 11, 2.2, .9, 3, "#ffffff", left="#f3eef4", right="#e9e2ec")   # 베개
    R.box(0.25, 6.3, 11, 2.9, 2.9, 2, "#ffc6d5", left="#f4a3bb", right="#f0a0b8")  # 이불
    R.poly([P(0.25, 6.3, 13), P(3.15, 6.3, 13), P(3.15, 6.7, 13), P(0.25, 6.7, 13)], "#ffffff")
    for (ii, jj) in [(0.9, 7.6), (2.2, 7.4), (1.5, 8.6), (2.6, 8.7)]:
        x, y = P(ii, jj, 13)
        for dx, dy in [(-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1)]:
            R.px(x + dx, y + dy, "#ff8fab")
    R.box(0.2, 9.25, 0, 3.0, .25, 12, frame)                   # 발판
    cx, cy = P(2.0, 6.0, 14)
    blit(R.img, CAT, CPAL, int(cx) - 5, int(cy) - 6)

    # ── 미니미 ──
    if show_minimi:
        mx, my = P(4.7, 4.5)
        blit(R.img, MINIMI, MPAL, int(mx) - 10, int(my) - 27)

    return R.img.resize((LW * SCALE, LH * SCALE), Image.NEAREST)


# ═══════════════ 프로필 기본 캐릭터 (오리지널: 새싹 토끼 '잔디') ═══════════════
# 머리 위 새싹은 잔디를 심을수록 자라는 개발자라는 뜻
SPROUT_BUNNY = [
    "....ooo..........ooo....",
    "...oWWWo...gg...oWWWo...",
    "...oWPWo..gGGg..oWPWo...",
    "...oWPWo..gGGgg.oWPWo...",
    "...oWPWo...gg...oWPWo...",
    "...oWPWo...g....oWPWo...",
    "...oWWWoooogoooooWWWo...",
    "..ooWWWWWWWWWWWWWWWWoo..",
    ".oWWWWWWWWWWWWWWWWWWWWo.",
    ".oWWWWWWWWWWWWWWWWWWWWo.",
    "oWWWWWWWWWWWWWWWWWWWWWWo",
    "oWWWWWEEWWWWWWWWEEWWWWWo",
    "oWWWWWEeWWWWWWWWEeWWWWWo",
    "oWWWWWEEWWWWWWWWEEWWWWWo",
    "oWWWBBWWWWoWWoWWWWBBWWWo",
    "oWWWWWWWWWWooWWWWWWWWWWo",
    ".oWWWWWWWWWWWWWWWWWWWWo.",
    ".owWWWWWWWWWWWWWWWWWWwo.",
    "..owwWWWWWWWWWWWWWWwwo..",
    "...oowwwwwwwwwwwwwwoo...",
    "...oRRRRRRRRRRRRRRRRo...",
    "..oWWoWWWWWWWWWWWWoWWo..",
    "..oWWoWWWWWWWWWWWWoWWo..",
    "...ooWWWWWWWWWWWWWWoo...",
    "....oWWWo......oWWWo....",
    ".....ooo........ooo.....",
]
BPAL = {
    "o": "#4a3a3a", "W": "#ffffff", "w": "#efe6e8", "P": "#ffc0cc", "B": "#ffaab8",
    "E": "#2b2020", "e": "#ffffff", "G": "#7fd07a", "g": "#3f8a45", "R": "#ff8fab",
}
for _r in SPROUT_BUNNY:
    assert len(_r) == 24, _r
