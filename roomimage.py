# -*- coding: utf-8 -*-
"""내 방 그림(images/room.png) 위에 움직이는 요소를 얹는 모듈.

config.toml 의 [room_image] 에 적은 좌표(원본 그림 픽셀 기준)를 사용합니다.
  - window_panes : 창문 유리 칸의 꼭짓점들 → 시간대별 하늘로 바뀜
  - calendar     : 벽에 붙는 잔디 달력 위치/기울기
  - crop         : 미니룸 칸에 보여줄 부분
"""
import math
import os
import random

from PIL import Image, ImageDraw

from pixelart import LEVEL, level, rgb


# ═══════════════ 시간대별 하늘 ═══════════════
SKIES = {
    #  이름      위 → 아래 색
    "night":   ["#0f1736", "#18224a", "#222f5e", "#2b3a6b"],
    "dawn":    ["#28356a", "#5a5a96", "#a07fb6", "#e7a6c0", "#ffd0c4"],
    "morning": ["#8fd2ff", "#b5e3ff", "#d9f2ff", "#fff3cf"],
    "day":     ["#5fb9ff", "#7ec8ff", "#a3d9ff", "#c8ebff"],
    "sunset":  ["#6c5fa8", "#b76fa8", "#f08f9b", "#ffb07a", "#ffd58a"],
    "evening": ["#1c2452", "#30386e", "#4a4a86", "#6a5a96"],
}


def sky_kind(hour):
    """한국 시간 기준: 5~11시 아침, 11~16시 낮, 16~18시 노을, 나머지 밤"""
    if 5 <= hour < 11:
        return "morning"
    if 11 <= hour < 16:
        return "day"
    if 16 <= hour < 18:
        return "sunset"
    return "night"

def sky_from_image(path, w, h, focus=0.5, zoom=1.3):
    """하늘 그림을 창문 크기(w x h)에 맞게 채운다.
    가로는 창문의 zoom 배 크기로 맞추고, 모자라는 위/아래는 하늘 맨 윗줄/아랫줄 색으로 늘려 채움.
    focus: 가로로 어느 쪽을 보여줄지 (0 왼쪽 ~ 1 오른쪽)"""
    src = Image.open(path).convert("RGBA")
    sc = w * zoom / src.width
    rs = src.resize((max(w, round(src.width * sc)), max(1, round(src.height * sc))), Image.LANCZOS)
    if rs.height < h:
        pad = Image.new("RGBA", (rs.width, h))
        top = (h - rs.height) // 2
        pad.paste(rs.crop((0, 0, rs.width, 1)).resize((rs.width, top + 1)), (0, 0))
        pad.paste(rs.crop((0, rs.height - 1, rs.width, rs.height)).resize((rs.width, h - top - rs.height + 1)), (0, top + rs.height - 1))
        pad.paste(rs, (0, top))
        rs = pad
    left = round((rs.width - w) * min(1, max(0, focus)))
    top = (rs.height - h) // 2
    return rs.crop((left, top, left + w, top + h))


def draw_sky(w, h, kind, seed=3):
    """w x h 크기의 저해상도 도트 하늘"""
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    cols = SKIES[kind]
    band = h / len(cols)
    for n, c in enumerate(cols):
        d.rectangle([0, int(n * band), w, int((n + 1) * band) + 1], fill=rgb(c))
    # 띠 경계에 디더링
    p = im.load()
    for n in range(1, len(cols)):
        y = int(n * band)
        for x in range(0, w, 2):
            if 0 < y < h:
                p[x + (n % 2) if x + 1 < w else x, y - 1] = rgb(cols[n])
    rnd = random.Random(seed)

    def cloud(cx, cy, s, col, shade):
        for dx, dy, r in [(-s, 0, s), (0, -s * .6, s * 1.1), (s, 0, s * .9), (s * 1.8, s * .2, s * .6), (-s * 1.8, s * .2, s * .6)]:
            d.ellipse([cx + dx - r, cy + dy - r * .7, cx + dx + r, cy + dy + r * .7], fill=rgb(col))
        d.rectangle([cx - s * 2.2, cy + s * .2, cx + s * 2.3, cy + s * .55], fill=rgb(shade))

    if kind in ("night", "evening", "dawn"):
        n_star = {"night": 26, "evening": 14, "dawn": 7}[kind]
        for _ in range(n_star):
            x, y = rnd.randrange(w), rnd.randrange(int(h * .7))
            p[x, y] = rgb("#ffffff" if rnd.random() < .6 else "#fff2a8")
        if kind != "dawn":  # 초승달
            mx, my, r = int(w * .7), int(h * .2), 4
            d.ellipse([mx - r, my - r, mx + r, my + r], fill=rgb("#fff4c2"))
            d.ellipse([mx - r + 3, my - r - 1, mx + r + 3, my + r - 1], fill=rgb(cols[0]))
    if kind == "dawn":
        cloud(w * .3, h * .78, 3, "#f3b8cc", "#d996b8")
    if kind == "morning":
        d.ellipse([w * .15 - 5, h * .82 - 5, w * .15 + 5, h * .82 + 5], fill=rgb("#fff0a0"))
        cloud(w * .65, h * .35, 4, "#ffffff", "#e3f2ff")
    if kind == "day":
        d.ellipse([w * .78 - 4, h * .14 - 4, w * .78 + 4, h * .14 + 4], fill=rgb("#fff6b0"))
        cloud(w * .3, h * .3, 4, "#ffffff", "#dcefff")
        cloud(w * .7, h * .62, 5, "#ffffff", "#dcefff")
        cloud(w * .2, h * .85, 3, "#ffffff", "#dcefff")
    if kind == "sunset":
        d.ellipse([w * .35 - 6, h * .86 - 6, w * .35 + 6, h * .86 + 6], fill=rgb("#ff8a5c"))
        cloud(w * .25, h * .45, 4, "#ffc2a0", "#f39a8c")
        cloud(w * .72, h * .7, 5, "#ffd3a0", "#f6a68a")
        cloud(w * .65, h * .25, 3, "#e9a3c0", "#c987b0")
    return im


# ═══════════════ 잔디 달력 카드 ═══════════════
def calendar_card(recent, w, h, px_size):
    """평평한 달력 카드 (나중에 벽 기울기에 맞춰 비틀어 붙임)"""
    lw, lh = max(1, w // px_size), max(1, h // px_size)
    im = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ol = rgb("#d995ab") + (255,)   # 테두리 (연한 핑크)
    d.rectangle([1, 2, lw - 2, lh - 2], fill=(255, 255, 255, 255), outline=ol)
    for (x, y) in [(1, 2), (lw - 2, 2), (1, lh - 2), (lw - 2, lh - 2)]:
        im.putpixel((x, y), (0, 0, 0, 0))
    hb = max(5, lh // 5)  # 머리 띠
    d.rectangle([2, 3, lw - 3, 3 + hb], fill=rgb("#ffb3c7") + (255,))
    d.line([2, 4 + hb, lw - 3, 4 + hb], fill=rgb("#f08aa8") + (255,))
    for rx in (lw // 4, lw * 3 // 4):  # 고리
        d.rectangle([rx - 1, 0, rx, 4], fill=ol)
    rec = recent[-84:]
    mx = max(rec) if rec else 1
    gx0, gy0 = 3, hb + 7
    pitch = max(2, min((lw - 6) // 12, (lh - gy0 - 5) // 7))
    cell = max(1, pitch - 1)
    gx0 = (lw - pitch * 12 + 1) // 2
    for n, c in enumerate(rec):
        col, row = n // 7, n % 7
        x, y = gx0 + col * pitch, gy0 + row * pitch
        d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=rgb(LEVEL[level(c, mx)]) + (255,))
    big = im.resize((lw * px_size, lh * px_size), Image.NEAREST)
    return big, (hb + 4) * px_size


def shear_paste(base, card, tlx, tly, slope):
    """카드를 (tlx,tly)에 붙이되 x 방향으로 갈수록 slope 만큼 내려가게 비튼다"""
    layer = card.transform(base.size, Image.AFFINE,
                           (1, 0, -tlx, -slope, 1, slope * tlx - tly), resample=Image.NEAREST)
    base.alpha_composite(layer)


# ═══════════════ 전체 ═══════════════
def render(path, rc, d):
    """반환: (잘라낸 방 그림, 원본→잘라낸 좌표 정보, 달력 머리띠 높이)"""
    im = Image.open(path).convert("RGBA")
    hour = d["now"].hour

    panes = rc.get("window_panes") or []
    if panes:
        xs = [x for pane in panes for x, _ in pane]
        ys = [y for pane in panes for _, y in pane]
        x0, y0, x1, y1 = min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6   # 유리 가장자리까지 넉넉히
        ps = int(rc.get("sky_pixel", 3))
        kind = sky_kind(hour)
        si = (rc.get("sky_images") or {}).get(kind)
        si = si and os.path.join(os.path.dirname(os.path.abspath(__file__)), si)
        if si and os.path.exists(si):   # 내 하늘 그림
            # 창문 기울기 (첫 유리 칸 윗변). 그림도 같은 각도로 비틀어서 벽에 붙은 것처럼
            (ax, ay), (bx_, by_) = panes[0][0], panes[0][1]
            slope = rc.get("sky_slope", (by_ - ay) / (bx_ - ax) if bx_ != ax else 0)
            w, h = x1 - x0 + 1, y1 - y0 + 1
            extra = math.ceil(abs(slope) * w)
            flat = sky_from_image(si, w, h + extra, float((rc.get("sky_focus") or {}).get(kind, 0.5)), float(rc.get("sky_zoom", 1.3)))
            off = extra if slope > 0 else 0
            sky = flat.transform((w, h), Image.AFFINE, (1, 0, 0, -slope, 1, off), resample=Image.BICUBIC)
        else:
            sky = draw_sky(math.ceil((x1 - x0) / ps) + 1, math.ceil((y1 - y0) / ps) + 1, kind)
            sky = sky.resize((sky.width * ps, sky.height * ps), Image.NEAREST).convert("RGBA")
        wm = rc.get("window_mask") and os.path.join(os.path.dirname(os.path.abspath(__file__)), rc["window_mask"])
        if wm and os.path.exists(wm):   # 유리 모양 그대로 (흰 부분)
            mask = Image.open(wm).convert("L")
        else:
            mask = Image.new("L", im.size, 0)
            md = ImageDraw.Draw(mask)
            for pane in panes:
                md.polygon([tuple(p) for p in pane], fill=255)
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        layer.paste(sky, (x0, y0))
        im.paste(layer, (0, 0), mask)

    cal = rc.get("calendar")
    head_h = 0
    if cal:
        card, head_h = calendar_card(d["recent"], int(cal["width"]), int(cal["height"]), int(cal.get("pixel", 3)))
        shear_paste(im, card, cal["x"], cal["y"], cal.get("slope", 0.5))

    crop = rc.get("crop") or [0, 0, im.width, im.height]
    if rc.get("remove_outline"):
        im = cut_background(im)
    return im.crop(tuple(crop)), crop, head_h


def cut_background(im):
    """그림 바깥의 흰 배경과 회색 테두리를 투명하게"""
    rgbim = im.convert("RGB")
    w, h = rgbim.size
    p = rgbim.load()
    out = im.copy()
    o = out.load()
    seen = bytearray(w * h)
    stack = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]

    def bgish(c):
        r, g, b = c
        if min(r, g, b) > 212 and max(r, g, b) - min(r, g, b) < 12:
            return True
        return abs(r - g) < 10 and abs(g - b) < 14 and 90 <= r <= 212
    while stack:
        x, y = stack.pop()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y * w + x]:
            continue
        seen[y * w + x] = 1
        if not bgish(p[x, y]):
            continue
        o[x, y] = (0, 0, 0, 0)
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return out


def fit(room, crop, box_w, box_h, bg):
    """잘라낸 방 그림을 미니룸 칸(box_w x box_h) 가운데에 맞춘다"""
    sc = min(box_w / room.width, box_h / room.height)
    rw, rh = round(room.width * sc), round(room.height * sc)
    canvas = Image.new("RGBA", (box_w, box_h), rgb(bg) + (255,) if bg else (0, 0, 0, 0))   # bg 가 없으면 투명
    ox, oy = (box_w - rw) // 2, box_h - rh
    canvas.alpha_composite(room.resize((rw, rh), Image.LANCZOS), (ox, oy))
    return (canvas.convert("RGB") if bg else canvas), sc, ox, oy
