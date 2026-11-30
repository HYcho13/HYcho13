# -*- coding: utf-8 -*-
"""아늑한 크림색 미니룸 도트 그림 (기본 방).

218x160 픽셀 캔버스에 그린 뒤 2배로 키워 436x320 으로 씁니다.
  - 창밖 하늘: 한국 시간대별 (roomimage.draw_sky)
  - 벽 달력: 최근 12주 잔디
  - 자명종: 실제 시각
  - 좌식 테이블에서 공부하는 새싹 토끼
"""
import math

from PIL import Image, ImageDraw

from pixelart import LEVEL, level, rgb, shade
from roomimage import draw_sky, sky_kind

LW, LH, SCALE = 218, 160, 2
U, N, WH = 10, 9, 62
X0, Y0 = 109, 68

OUT = "#9c8f86"        # 방 외곽선
WALL_L = "#f1e2cf"     # 왼쪽 벽
WALL_R = "#f7ecdd"     # 오른쪽 벽
FLOOR = "#fbf4ea"
PINK, PINK_D, PINK_L = "#f6a2b6", "#d97890", "#ffc9d6"


def P(i, j, k=0.0):
    return (X0 + (i - j) * U, Y0 + (i + j) * U / 2 - k)


def screen(i, j, k=0.0):
    x, y = P(i, j, k)
    return x * SCALE, y * SCALE


def C(c):
    return rgb(c) if isinstance(c, str) else tuple(c)


class Canvas:
    def __init__(self, bg):
        self.img = Image.new("RGBA", (LW, LH), C(bg) + (255,))
        self.d = ImageDraw.Draw(self.img)

    def poly(self, pts, fill, outline=None):
        self.d.polygon([(round(x), round(y)) for x, y in pts], fill=C(fill),
                       outline=C(outline) if outline else None)

    def line(self, a, b, col, w=1):
        self.d.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], fill=C(col), width=w)

    def px(self, x, y, col):
        x, y = round(x), round(y)
        if 0 <= x < LW and 0 <= y < LH:
            self.img.putpixel((x, y), C(col) + (255,))

    def ell(self, cx, cy, rx, ry, fill, outline=None):
        self.d.ellipse([round(cx - rx), round(cy - ry), round(cx + rx), round(cy + ry)], fill=C(fill),
                       outline=C(outline) if outline else None)

    def mask(self, pts):
        m = Image.new("L", (LW, LH), 0)
        ImageDraw.Draw(m).polygon([(round(x), round(y)) for x, y in pts], fill=255)
        return m

    def shadow(self, pts, a=40):
        layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon([(round(x), round(y)) for x, y in pts], fill=(150, 110, 100, a))
        self.img.alpha_composite(layer)

    def sprite(self, rows, pal, x0, y0):
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch != ".":
                    self.px(x0 + c, y0 + r, pal[ch])

    def box(self, i, j, k, di, dj, dk, col, top=None, ol=None):
        ol = ol or shade(col, .7)
        self.poly([P(i, j + dj, k), P(i + di, j + dj, k), P(i + di, j + dj, k + dk), P(i, j + dj, k + dk)], col, ol)
        self.poly([P(i + di, j, k), P(i + di, j + dj, k), P(i + di, j + dj, k + dk), P(i + di, j, k + dk)], shade(col, .88), ol)
        self.poly([P(i, j, k + dk), P(i + di, j, k + dk), P(i + di, j + dj, k + dk), P(i, j + dj, k + dk)], top or shade(col, 1.12), ol)

    def iso_disc(self, ci, cj, r, k, fill, outline=None, n=48):
        pts = [P(ci + r * math.cos(t), cj + r * math.sin(t), k) for t in (2 * math.pi * q / n for q in range(n))]
        self.poly(pts, fill, outline)
        return pts


# ─────────── 스프라이트 ───────────
TEDDY = [
    ".oo.....oo.",
    "obbo...obbo",
    "obBBoooBBbo",
    ".oBBBBBBBo.",
    "oBBkBBBkBBo",
    "oBBBllllBBo",
    "oBBBlkklBBo",
    ".oBBBllBBo.",
    "oBBoBBBBoBBo"[:11],
    "oBBBBBBBBBo",
    "obBBBBBBBbo",
    ".oBBooooBBo",
    "..oo....oo.",
]
TPAL = {"o": "#5a3a2a", "B": "#b07a4c", "b": "#8a5a36", "k": "#2a1a14", "l": "#e2b88c"}

STAR_PLUSH = [
    "....o....",
    "...oSo...",
    "oooSSSooo",
    "oSSSSSSSo",
    ".oSkSkSo.",
    "..oSSSo..",
    ".oSSoSSo.",
    ".oo...oo.",
]
SPPAL = {"o": "#2f2f36", "S": "#55555f", "k": "#e8e8f0"}

MINI_BUNNY = [
    "..oo......oo..",
    ".oWPo....oWPo.",
    ".oWPo.gg.oWPo.",
    ".oWWooogooWWo.",
    "oWWWWWWWWWWWWo",
    "oWWEWWWWWWEWWo",
    "oWBWWWooWWWBWo",
    "oWWWWWWWWWWWWo",
    ".owWWWWWWWWwo.",
    "..oowwwwwwoo..",
    ".oWWWWWWWWWWo.",
    "oWWWWWWWWWWWWo",
    "oWWWWWWWWWWWWo",
    ".oooooooooooo.",
]
MBPAL = {"o": "#4a3a3a", "W": "#ffffff", "w": "#efe6e8", "P": "#ffc0cc", "B": "#ffaab8",
         "E": "#2b2020", "g": "#5fb85a"}


# ─────────── 방 ───────────
def draw(d, bg="#fdf1f4"):
    cv = Canvas(bg)
    now = d["now"]

    # 벽
    lw = [P(0, 0, 0), P(0, N, 0), P(0, N, WH), P(0, 0, WH)]
    rw = [P(0, 0, 0), P(N, 0, 0), P(N, 0, WH), P(0, 0, WH)]
    cv.poly(lw, WALL_L)
    cv.poly(rw, WALL_R)
    # 구석 쪽 은은한 그림자 (디더링)
    m = cv.mask(lw).load()
    p = cv.img.load()
    cx0 = P(0, 0)[0]
    for y in range(LH):
        for x in range(LW):
            if m[x, y] and cx0 - 14 < x < cx0 and (x + y) % 2 == 0:
                p[x, y] = C(shade(WALL_L, .96)) + (255,)
    # 걸레받이
    for pts in ([P(0, 0, 0), P(0, N, 0), P(0, N, 3), P(0, 0, 3)], [P(0, 0, 0), P(N, 0, 0), P(N, 0, 3), P(0, 0, 3)]):
        cv.poly(pts, "#fffaf3")
    cv.line(P(0, 0, 0), P(0, 0, WH), shade(WALL_L, .9))

    # 바닥
    fl = [P(0, 0), P(N, 0), P(N, N), P(0, N)]
    cv.poly(fl, FLOOR)
    fm = cv.mask(fl).load()
    for y in range(LH):
        for x in range(LW):
            if fm[x, y] and (x * 3 + y * 7) % 41 == 0:
                p[x, y] = C("#f3e8da") + (255,)

    # ── 창문 (왼쪽 벽) : 시간대 하늘 ──
    j0, j1, k0, k1 = 1.3, 4.6, 22, 52
    cv.poly([P(0, j0 - .2, k0 - 2), P(0, j1 + .2, k0 - 2), P(0, j1 + .2, k1 + 2), P(0, j0 - .2, k1 + 2)], PINK, PINK_D)
    panes = [(j0 + .15, (j0 + j1) / 2 - .1), ((j0 + j1) / 2 + .1, j1 - .15)]
    pane_pts = [[P(0, a, k0 + 1.5), P(0, b, k0 + 1.5), P(0, b, k1 - 1.5), P(0, a, k1 - 1.5)] for a, b in panes]
    xs = [x for pp in pane_pts for x, _ in pp]
    ys = [y for pp in pane_pts for _, y in pp]
    bx0, by0 = int(min(xs)), int(min(ys))
    sky = draw_sky(int(max(xs)) - bx0 + 2, int(max(ys)) - by0 + 2, sky_kind(now.hour)).convert("RGBA")
    layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    layer.paste(sky, (bx0, by0))
    sm = Image.new("L", (LW, LH), 0)
    for pp in pane_pts:
        ImageDraw.Draw(sm).polygon([(round(x), round(y)) for x, y in pp], fill=255)
    cv.img.paste(layer, (0, 0), sm)
    for pp in pane_pts:
        for a, b in zip(pp, pp[1:] + pp[:1]):
            cv.line(a, b, PINK_D)
    hx, hy = P(0, (j0 + j1) / 2, (k0 + k1) / 2)
    cv.line((hx, hy - 2), (hx, hy + 2), "#ffffff")
    cv.poly([P(0, j0 - .3, k0 - 3), P(0, j1 + .3, k0 - 3), P(.35, j1 + .3, k0 - 3), P(.35, j0 - .3, k0 - 3)], PINK_L, PINK_D)

    # ── 벽 달력 (오른쪽 벽) : 최근 12주 잔디 ──
    ci0, ci1, ck0, ck1 = 3.0, 6.6, 24, 54
    cv.poly([P(ci0, .02, ck0), P(ci1, .02, ck0), P(ci1, .02, ck1), P(ci0, .02, ck1)], "#ffffff", "#4a3a3a")
    cv.poly([P(ci0 + .05, .03, ck1 - 8), P(ci1 - .05, .03, ck1 - 8), P(ci1 - .05, .03, ck1 - 1), P(ci0 + .05, .03, ck1 - 1)], "#ffb3c7")
    cv.line(P(ci0 + .05, .03, ck1 - 8), P(ci1 - .05, .03, ck1 - 8), "#f08aa8")
    for ii in (ci0 + .8, ci1 - .8):
        x, y = P(ii, .03, ck1 + 2)
        cv.line((x, y), (x, y + 3), "#4a3a3a")
    rec = d["recent"][-84:]
    mx = max(rec) if rec else 1
    pitch = (ci1 - ci0 - .5) / 12
    for n, c in enumerate(rec):
        col, row = n // 7, n % 7
        x, y = P(ci0 + .3 + col * pitch, .03, ck1 - 11 - row * 2.6)
        for dx in (0, 1):
            cv.px(x + dx, y + dx / 2, LEVEL[level(c, mx)])
            cv.px(x + dx, y + dx / 2 + 1, LEVEL[level(c, mx)])

    # ── 아치 문 (오른쪽 벽, 앞쪽) ──
    di0, di1, dk = 7.0, 8.5, 40
    arch = [P(di0, .01, 0), P(di1, .01, 0), P(di1, .01, dk - 8)]
    for t in range(0, 181, 15):
        a = math.radians(t)
        arch.append(P((di0 + di1) / 2 + (di1 - di0) / 2 * math.cos(a), .01, dk - 8 + 8 * math.sin(a)))
    arch.append(P(di0, .01, dk - 8))
    cv.poly(arch, PINK, PINK_D)
    kx, ky = P(di0 + .3, .02, 18)
    cv.ell(kx, ky, 1, 1, "#ffffff", "#c46a80")
    cv.line(P(di1 - .15, .02, 2), P(di1 - .15, .02, dk - 9), PINK_L)

    # ── 그림자 ──
    cv.shadow([P(1.3, 2.0), P(5.4, 2.0), P(5.4, 5.3), P(1.3, 5.3)], 30)

    # ── 이불 (구름 테두리) ──
    bi, bj, bdi, bdj = 1.4, 2.0, 3.8, 3.1
    cv.box(bi, bj, 0, bdi, bdj, 3, "#f4ede4", top="#fbf6ef", ol="#c9b8a8")      # 요
    cv.box(bi + .1, bj + .1, 3, 1.0, bdj - .2, 3, "#ffffff", top="#ffffff", ol="#cdbdb0")  # 베개
    cv.box(bi + 1.2, bj + .05, 3, bdi - 1.3, bdj - .1, 4, "#fffdf8", top="#ffffff", ol="#cdbdb0")  # 덮는 이불
    # 몽글몽글 가장자리
    for t in range(13):
        jj = bj + .1 + t * (bdj - .2) / 12
        x, y = P(bi + bdi - .1, jj, 4)
        cv.ell(x, y, 2, 1.5, "#ffffff", "#bfae9f")
    for t in range(9):
        ii = bi + 1.3 + t * (bdi - 1.4) / 8
        x, y = P(ii, bj + bdj - .05, 4)
        cv.ell(x, y, 2, 1.5, "#ffffff", "#bfae9f")
    for (ii, jj) in [(3.0, 3.0), (4.2, 3.9), (2.6, 4.3)]:  # 구름 무늬
        x, y = P(ii, jj, 7)
        cv.ell(x, y, 3, 1.5, "#efe6da")
    # 곰인형
    tx, ty = P(1.9, 3.2, 6)
    cv.sprite(TEDDY, TPAL, int(tx) - 5, int(ty) - 12)

    # ── 자명종 + 별 쿠션 (왼쪽 앞) ──
    ax, ay = P(1.0, 6.6, 0)
    cv.ell(ax, ay + 1, 7, 2, (225, 205, 200))
    cv.ell(ax - 4, ay - 14, 3, 3, PINK, PINK_D)   # 벨
    cv.ell(ax + 4, ay - 14, 3, 3, PINK, PINK_D)
    cv.ell(ax, ay - 8, 7, 7, PINK, PINK_D)
    cv.ell(ax, ay - 8, 5, 5, "#ffffff", "#e7c9d1")
    cv.line((ax - 4, ay - 1), (ax - 5, ay + 1), PINK_D)
    cv.line((ax + 4, ay - 1), (ax + 5, ay + 1), PINK_D)
    hr, mn = now.hour % 12, now.minute
    ha = math.radians((hr + mn / 60) * 30 - 90)
    ma = math.radians(mn * 6 - 90)
    cv.line((ax, ay - 8), (ax + 2.6 * math.cos(ha), ay - 8 + 2.6 * math.sin(ha)), "#3a2a2a")
    cv.line((ax, ay - 8), (ax + 4 * math.cos(ma), ay - 8 + 4 * math.sin(ma)), "#6a5a5a")
    cv.sprite(STAR_PLUSH, SPPAL, int(ax) - 6, int(ay) - 24)

    # ── 동그란 러그 ──
    cv.iso_disc(3.2, 7.2, 1.3, 0, "#fde3ea", "#f0b9c8")
    for t in range(0, 360, 30):
        x, y = P(3.2 + 1.0 * math.cos(math.radians(t)), 7.2 + 1.0 * math.sin(math.radians(t)))
        cv.px(x, y, "#ffffff")

    # ── 슬리퍼 ──
    for (ii, jj) in [(2.4, 6.0), (3.1, 6.3)]:
        x, y = P(ii, jj)
        cv.ell(x, y, 3, 1.6, PINK, PINK_D)
        cv.ell(x - 1, y - .5, 1.5, .8, PINK_L)

    # ── 방석 + 공부하는 새싹 토끼 + 좌식 테이블 ──
    cv.iso_disc(5.0, 5.2, .8, 0, PINK_L, PINK_D)
    bx, by = P(5.0, 5.2, 2)
    cv.sprite(MINI_BUNNY, MBPAL, int(bx) - 7, int(by) - 15)
    ti, tj = 6.4, 6.6
    cv.shadow([P(ti - 1.3, tj - .9), P(ti + 1.5, tj - .9), P(ti + 1.5, tj + 1.7), P(ti - 1.3, tj + 1.7)], 22)
    for (a, b) in [(-.8, .1), (.7, -.4), (.1, .9), (.9, .7)]:  # 헤어핀 다리
        x, y = P(ti + a, tj + b, 0)
        cv.line((x, y), (x, y - 8), "#e7b2bf")
        cv.line((x + 1, y), (x + 1, y - 8), "#c98d9c")
    top = cv.iso_disc(ti, tj, 1.45, 9, PINK_D, PINK_D)
    cv.iso_disc(ti, tj, 1.45, 10, PINK, PINK_D)
    cv.iso_disc(ti - .1, tj - .1, 1.1, 10, "#f9b3c4")
    # 펼친 공책
    nx, ny = P(ti - .3, tj - .1, 10)
    cv.poly([(nx - 7, ny), (nx, ny - 3), (nx + 7, ny), (nx, ny + 3)], "#ffffff", "#9c8f86")
    cv.line((nx, ny - 3), (nx, ny + 3), "#cfc3b8")
    for k in (-1, 1):
        cv.line((nx - 5, ny + k * .5), (nx - 2, ny - 1 + k * .5), "#b9c7e6")
        cv.line((nx + 2, ny - 1 + k * .5 + 1), (nx + 5, ny + k * .5 + 1), "#b9c7e6")
    cv.line((nx + 4, ny + 3), (nx + 8, ny + 1), "#5fb85a")      # 연필
    cv.px(nx + 8, ny + 1, "#f2d3a0")
    # 책 더미
    sx, sy = P(ti + .6, tj - .6, 10)
    for n, col in enumerate(["#9cc3d9", "#a9d0e3", "#8fb6cf"]):
        cv.poly([(sx - 5, sy - n * 2), (sx, sy - 2.5 - n * 2), (sx + 5, sy - n * 2), (sx, sy + 2.5 - n * 2)],
                col, "#5e7f94")
    # 푸딩
    px_, py_ = P(ti + .3, tj + .7, 10)
    cv.ell(px_, py_, 4, 1.6, "#ffffff", "#c9b8a8")
    cv.poly([(px_ - 2.5, py_), (px_ - 1.5, py_ - 4), (px_ + 1.5, py_ - 4), (px_ + 2.5, py_)], "#ffd27a", "#c9963a")
    cv.line((px_ - 1.5, py_ - 4), (px_ + 1.5, py_ - 4), "#8a4a1a")

    # ── 화분 (오른쪽 벽 가운데) ──
    gx, gy = P(5.6, .6, 0)
    cv.poly([(gx - 3, gy - 5), (gx + 3, gy - 5), (gx + 2, gy), (gx - 2, gy)], "#e9b796", "#b07a5a")
    for dx, dy in [(-3, -8), (3, -9), (0, -11), (-1, -7), (2, -6)]:
        cv.ell(gx + dx, gy + dy, 2, 1.3, "#8fd08a", "#4f9a4a")

    # ── 방 외곽선, 벽 윗면 ──
    t = 1.0
    cv.poly([P(0, 0, WH), P(N, 0, WH), P(N, -t, WH), P(-t, -t, WH), P(-t, N, WH), P(0, N, WH)], "#efe7de", OUT)
    cv.poly([P(N, -t, WH), P(N, 0, WH), P(N, 0, 0), P(N, -t, 0)], "#d9cfc6", OUT)
    cv.poly([P(-t, N, WH), P(0, N, WH), P(0, N, 0), P(-t, N, 0)], "#d9cfc6", OUT)
    cv.poly([P(-t, N, 0), P(N, N, 0), P(N, -t, 0), P(N, -t, -3), P(N, N, -3), P(-t, N, -3)], "#d9cfc6", OUT)
    cv.line(P(0, N), P(N, N), OUT)
    cv.line(P(N, N), P(N, 0), OUT)

    img = cv.img.resize((LW * SCALE, LH * SCALE), Image.NEAREST).convert("RGB")
    anchors = {
        "bubble": screen(5.0, 5.2, 19),            # 토끼 머리 위
        "calendar": (screen(ci0, .03, ck1 - 1), (ci1 - ci0) * U * SCALE, 7 * SCALE),
    }
    return img, anchors
