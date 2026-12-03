# -*- coding: utf-8 -*-
"""MY_PROGRAMMING_ROOM : 깃허브 활동으로 자라는 미니홈피 SVG 생성기.

  python make_svg.py          # GITHUB_TOKEN 이 있으면 실제 활동 데이터로 생성
  python make_svg.py --demo   # 토큰 없이 예시 데이터로 미리보기

글자는 config.toml, 그림은 images 폴더에서 바꿉니다. (이 파일은 고칠 필요 없어요)
필요한 것: Python 3.11 이상, Pillow (pip install pillow)
"""
import base64
import datetime as dt
import io
import json
import math
import os
import random
import sys
import tomllib
import urllib.parse
import urllib.request

from PIL import Image

import pixelart as px
import roomimage as ri
import cozyroom as cz

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "config.toml"), "rb") as f:
    CFG = tomllib.load(f)

FONT = "'Dotum','돋움','Gulim','굴림','Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif"
KST = dt.timezone(dt.timedelta(hours=9))
W, H = 900, 600
TAGCOL = {"commit": "#e8695f", "repo": "#ec7fa9", "pr": "#9b6fd0", "issue": "#4fae7b", "star": "#e3a72f", "release": "#e8873a"}
out = []
add = out.append


# ═════════════════════════════ 데이터 ═════════════════════════════
def _req(url, token, body=None):
    headers = {"User-Agent": "minihompy-generator", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30) as r:
        return json.loads(r.read().decode())


GQL = """query($login:String!){ user(login:$login){
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ date contributionCount } } } }
  repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false,
               orderBy:{field:PUSHED_AT, direction:DESC}){
    totalCount nodes{ name stargazerCount pushedAt primaryLanguage{ name color } } } } }"""


def fetch(login, token):
    T = CFG["news"]
    u = _req("https://api.github.com/graphql", token, {"query": GQL, "variables": {"login": login}})
    if "errors" in u:
        raise RuntimeError(u["errors"])
    u = u["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    repos = u["repositories"]["nodes"]

    news = []
    calls = [0]

    def api(url):
        calls[0] += 1
        return _req(url, token) if calls[0] <= 15 else None

    def short(name):
        return clip(name, int(CFG["news"].get("repo_width", 14)))
    try:
        for e in _req(f"https://api.github.com/users/{login}/events/public?per_page=100", token):
            full = e["repo"]["name"]
            repo = short(full.split("/")[-1])
            p, t = e.get("payload", {}), e["type"]
            item = None
            if t == "PushEvent":
                commits = p.get("commits") or []
                msg = commits[-1]["message"] if commits else None
                if not msg and p.get("head"):
                    try:
                        c = api(f"https://api.github.com/repos/{full}/commits/{p['head']}")
                        msg = c and c["commit"]["message"]
                    except Exception:
                        msg = None
                if msg:
                    item = ("commit", T["commit"].format(repo=repo, msg=msg.splitlines()[0]))
                else:
                    item = ("commit", T["commit_nomsg"].format(repo=repo))
            elif t == "CreateEvent" and p.get("ref_type") == "repository":
                item = ("repo", T["new_repo"].format(repo=repo))
            elif t == "PullRequestEvent" and p.get("action") in ("opened", "closed"):
                pr = p.get("pull_request", {})
                if not pr.get("title") and pr.get("url"):
                    try:
                        pr = api(pr["url"]) or pr
                    except Exception:
                        pass
                title = pr.get("title") or f"#{p.get('number', '')}"
                if pr.get("merged") or pr.get("merged_at"):
                    item = ("pr", T["pr_merged"].format(title=title, repo=repo))
                elif p["action"] == "opened":
                    item = ("pr", T["pr_opened"].format(title=title, repo=repo))
            elif t == "IssuesEvent" and p.get("action") == "opened":
                if CFG["guestbook"]["keyword"] in p.get("issue", {}).get("title", ""):
                    continue  # 방명록은 소식에서 뺌
                item = ("issue", T["issue"].format(title=p.get("issue", {}).get("title", repo), repo=repo))
            elif t == "WatchEvent":
                item = ("star", T["star"].format(repo=short(full)))
            elif t == "ReleaseEvent":
                item = ("release", T["release"].format(repo=repo, tag=p.get("release", {}).get("tag_name", "")))
            if item and item not in news:
                news.append(item)
            if len(news) >= 4:
                break
    except Exception as ex:
        print("events skipped:", ex)
    # 소식이 4개가 안 되면 최근에 손댄 레포로 채움
    for r in repos:
        if len(news) >= 4:
            break
        if r.get("pushedAt"):
            d_ = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00")).astimezone(KST)
            item = ("repo", T["repo_pushed"].format(repo=short(r["name"]), date=d_.strftime("%m/%d")))
            if not any(short(r["name"]) in n[1] for n in news):
                news.append(item)

    guests = []
    try:
        kw = CFG["guestbook"]["keyword"]
        hide = set(CFG["guestbook"].get("hide", []))
        for it in _req(f"https://api.github.com/repos/{login}/{login}/issues?state=open&per_page=30", token):
            if kw in it.get("title", "") and "pull_request" not in it and it["user"]["login"] not in hide:
                body = (it.get("body") or "").strip().splitlines()
                guests.append((body[0] if body else it["title"], it["user"]["login"]))
    except Exception as ex:
        print("guestbook skipped:", ex)

    langs = {}
    for r in repos:
        if r["primaryLanguage"]:
            n = r["primaryLanguage"]["name"]
            langs.setdefault(n, [r["primaryLanguage"]["color"] or "#888888", 0])[1] += 1
    top = max(langs.items(), key=lambda kv: kv[1][1]) if langs else None
    return {
        "now": dt.datetime.now(KST),
        "days": [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]],
        "year_total": cal["totalContributions"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "book_colors": [(r["primaryLanguage"] or {}).get("color") or "#c9b8a8" for r in repos],
        "top_lang": (top[0], top[1][0]) if top else None,
        "news": news,
        "guests": guests,
    }


def demo():
    T = CFG["news"]
    now = dt.datetime.now(KST)
    rnd = random.Random(7)
    start = now.date() - dt.timedelta(days=364)
    days = [((start + dt.timedelta(d)).isoformat(), rnd.choice([0, 0, 1, 2, 3, 5, 8])) for d in range(365)]
    for k in range(1, 6):
        days[-k] = (days[-k][0], rnd.randint(1, 4))
    return {
        "now": now, "days": days, "year_total": sum(c for _, c in days), "repos": 11, "stars": 3,
        "book_colors": ["#3572A5", "#f1e05a", "#3178c6", "#e34c26", "#563d7c", "#3572A5", "#b07219",
                        "#f1e05a", "#3178c6", "#41b883", "#e34c26"],
        "top_lang": ("Python", "#3572A5"),
        "news": [("commit", T["commit"].format(repo="HYcho13", msg="미니홈피 업데이트")),
                 ("repo", T["new_repo"].format(repo="todo-app")),
                 ("pr", T["pr_merged"].format(title="로그인 기능 추가", repo="")),
                 ("star", T["star"].format(repo="awesome/python"))],
        "guests": [("놀러왔어요~ 미니룸 너무 귀엽다 ♥", "friend"), ("작업 화이팅!", "visitor")],
    }


def summarize(d):
    days = d["days"]
    today_s = d["now"].date().isoformat()
    idx = next((i for i, (s, _) in enumerate(days) if s == today_s), len(days) - 1)
    d["today"] = days[idx][1]
    i = idx if days[idx][1] > 0 else idx - 1
    streak = 0
    while i >= 0 and days[i][1] > 0:
        streak, i = streak + 1, i - 1
    d["streak"] = streak
    d["recent"] = [c for _, c in days[max(0, idx - 83): idx + 1]]
    return d


# ═════════════════════════════ 도구 ═════════════════════════════
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def dwidth(s):
    return sum(2 if ord(ch) > 0x2E80 else 1 for ch in str(s))


def clip(s, n):
    if dwidth(s) <= n:
        return s
    r = ""
    for ch in s:
        if dwidth(r + ch) > n - 2:
            break
        r += ch
    return r + "…"


def text(x, y, s, size=12, fill="#333", weight="normal", anchor="start", extra=""):
    if s == "" or s is None:
        return
    add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}" {extra}>{esc(s)}</text>')


# 탭/버튼 색 (위, 아래, 테두리)
BTN = CFG.get("colors", {}).get("buttons", ["#f27aa0", "#d9467a", "#b8335f"])

def img_path(key):
    p = CFG.get("images", {}).get(key, "")
    if p and os.path.exists(os.path.join(HERE, p)):
        return os.path.join(HERE, p)
    return None


def is_anim(path):
    return bool(path) and path.lower().endswith(".gif") and getattr(Image.open(path), "n_frames", 1) > 1


def gif_frames(path, max_size, trim=False):
    """움직이는 GIF를 프레임 목록으로 (trim=True면 투명한 여백을 잘라냄)"""
    src = Image.open(path)
    frames, durs = [], []
    for n in range(src.n_frames):
        src.seek(n)
        frames.append(src.convert("RGBA"))
        durs.append(max(20, src.info.get("duration", 80) or 80))
    if trim:
        box = None
        for fr in frames:
            b = fr.split()[3].point(lambda v: 255 if v > 20 else 0).getbbox()
            if b:
                box = b if not box else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        if box:
            frames = [fr.crop(box) for fr in frames]
    for fr in frames:
        fr.thumbnail(max_size, Image.LANCZOS)
    # 용량 줄이기: 원래 GIF처럼 256색 팔레트로
    frames = [fr.quantize(256, method=Image.Quantize.FASTOCTREE) for fr in frames]
    return frames, durs


def add_frames(frames, durs, x, y, w, h):
    """프레임을 번갈아 보여주는 SVG 애니메이션 (깃허브에서도 움직임)"""
    total, t = sum(durs), 0
    for n, (fr, du) in enumerate(zip(frames, durs)):
        a, b = t / total, (t + du) / total
        t += du
        if n == 0:
            vals, keys = "1;0", f"0;{b:.4f}"
        elif n == len(frames) - 1:
            vals, keys = "0;1", f"0;{a:.4f}"
        else:
            vals, keys = "0;1;0", f"0;{a:.4f};{b:.4f}"
        add(f'<image x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" preserveAspectRatio="xMidYMax meet" '
            f'opacity="{1 if n == 0 else 0}" href="{data_uri(fr, "PNG", optimize=True)}">'
            f'<animate attributeName="opacity" values="{vals}" keyTimes="{keys}" calcMode="discrete" '
            f'dur="{total/1000:.3f}s" repeatCount="indefinite"/></image>')


def data_uri(im, fmt="PNG", **kw):
    buf = io.BytesIO()
    im.save(buf, fmt, **kw)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def load_image(path, max_size):
    im = Image.open(path)
    im.seek(0)
    im = im.convert("RGBA")
    im.thumbnail(max_size, Image.LANCZOS)
    return im


def px_path(cells, P, ox, oy):
    """도트 칸 목록 → SVG path (P 픽셀 크기 네모들)"""
    return "".join(f"M{ox + cx * P:.0f},{oy + cy * P:.0f}h{P}v{P}h-{P}z" for cx, cy in cells)


def star_notes(rc, to_screen):
    """검은 별(알람시계 위)에서 도트 음표가 퐁퐁 나와 위로 떠오름"""
    at = rc.get("notes_at")
    if not at:
        return
    P = int(rc.get("fx_pixel", 2))
    x, y = to_screen(*at)
    x, y = round(x / P) * P, round(y / P) * P
    eighth = [(2, 0), (3, 0), (2, 1), (4, 1), (2, 2), (4, 2), (2, 3), (0, 4), (1, 4), (2, 4), (0, 5), (1, 5), (2, 5)]  # ♪
    double = [(1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (1, 1), (5, 1), (1, 2), (5, 2), (1, 3), (5, 3),
              (0, 4), (1, 4), (4, 4), (5, 4), (0, 5), (1, 5), (4, 5), (5, 5)]                                         # ♫
    cols = rc.get("notes_colors", ["#e0578a", "#9b6fd0", "#f48fac"])
    dur = 4.8
    for n, (shape, dx) in enumerate([(eighth, 10), (double, 16), (eighth, 6)]):
        beg = n * dur / 3
        # 부드럽게: 좌우로 살랑이며 천천히 위로 (도트 모양은 그대로, 움직임만 매끄럽게)
        pts = ";".join(f"{dx * t / 8 + math.sin(t * 1.2 + n) * 3:.1f} {-t * 6:.1f}" for t in range(9))
        add(f'<g opacity="0" shape-rendering="crispEdges"><path d="{px_path(shape, P, x, y)}" fill="{cols[n % len(cols)]}"/>'
            f'<animateTransform attributeName="transform" type="translate" values="{pts}" calcMode="spline" '
            f'keySplines="{";".join([".4 0 .6 1"] * 8)}" dur="{dur}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.65;1" dur="{dur}s" begin="{beg:.1f}s" repeatCount="indefinite"/></g>')


def window_fx(rc, to_screen, kind):
    """창문 유리 위 도트 효과: 밤=반짝이는 별·반딧불, 낮=반짝이는 해, 아침/노을=은은한 일렁임"""
    if not rc.get("window_fx", True):
        return
    panes = rc.get("window_panes") or []
    if not panes:
        return
    P = int(rc.get("fx_pixel", 2))            # 효과 도트 크기(px)
    polys = [[to_screen(x, y) for x, y in p] for p in panes]
    add('<clipPath id="glass">' + "".join(
        '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in p) + '"/>' for p in polys) + '</clipPath>')
    (ax, ay), (bx_, by_) = polys[0][0], polys[0][1]
    slope = (by_ - ay) / (bx_ - ax) if bx_ != ax else 0
    rnd = random.Random(5)
    snap = lambda v: round(v / P) * P

    def inside(p=None):
        p = p or rnd.choice(polys)
        u, v = rnd.uniform(.15, .85), rnd.uniform(.15, .85)
        (tx, ty), (rx, ry), (bx2, by2), (lx, ly) = p
        top = (tx + (rx - tx) * u, ty + (ry - ty) * u)
        bot = (lx + (bx2 - lx) * u, ly + (by2 - ly) * u)
        return snap(top[0] + (bot[0] - top[0]) * v), snap(top[1] + (bot[1] - top[1]) * v)

    def blink(peak, dur, beg, vals=None):
        return (f'<animate attributeName="opacity" values="{vals or f"0;{peak};0"}" dur="{dur:.1f}s" '
                f'begin="{beg:.1f}s" repeatCount="indefinite"/>')

    add('<g clip-path="url(#glass)" shape-rendering="crispEdges">')
    if kind in ("night", "evening"):
        for n in range(6):    # 반짝이는 별 (도트 십자)
            x, y = inside()
            sp = max(1, P // 2)   # 별은 효과 도트의 절반 크기로 작게
            cells = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
            add(f'<path d="{px_path(cells, sp, x, y)}" fill="#fff4c4" opacity="0">'
                f'{blink(.7, rnd.uniform(2.2, 3.6), -rnd.uniform(0, 3))}</path>')
        for n in range(4):    # 반딧불 (도트 한 칸 + 옅은 테두리, 칸 단위로 이동)
            x, y = inside()
            steps = [(0, 0)]
            for _ in range(5):
                steps.append((steps[-1][0] + rnd.choice([-1, 0, 1]) * P * 2, steps[-1][1] + rnd.choice([-1, 0, 1]) * P * 2))
            steps.append((0, 0))
            dur, beg = rnd.uniform(5, 8), -rnd.uniform(0, 6)
            vals = ";".join(f"{dx} {dy}" for dx, dy in steps)
            add(f'<g opacity="0"><path d="{px_path([(-1, 0), (1, 0), (0, -1), (0, 1)], P, x, y)}" fill="#d8ff5a" opacity=".35"/>'
                f'<path d="{px_path([(0, 0)], P, x, y)}" fill="#f6ffb0"/>'
                f'<animateTransform attributeName="transform" type="translate" values="{vals}" calcMode="discrete" '
                f'dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
                f'{blink(.8, dur / 2, beg, "0;.8;.2;.8;0")}</g>')
    elif kind == "day":
        p = polys[-1]
        sx = snap(p[0][0] + (p[1][0] - p[0][0]) * .55)
        sy = snap(p[0][1] + (p[1][1] - p[0][1]) * .55 + 16)
        R = 5
        disk = [(cx, cy) for cx in range(-R, R + 1) for cy in range(-R, R + 1) if cx * cx + cy * cy <= R * R + 1]
        rim = [(cx, cy) for cx, cy in disk if (cx + 1) ** 2 + cy ** 2 > R * R + 1 or (cx - 1) ** 2 + cy ** 2 > R * R + 1
               or cx ** 2 + (cy + 1) ** 2 > R * R + 1 or cx ** 2 + (cy - 1) ** 2 > R * R + 1]
        bob = ";".join(f"0 {-v * P}" for v in (0, 1, 2, 2, 1, 0))   # 도트 한 칸씩 둥실
        add(f'<g><animateTransform attributeName="transform" type="translate" values="{bob}" calcMode="discrete" '
            f'dur="3s" repeatCount="indefinite"/>')
        add(f'<path d="{px_path(disk, P, sx, sy)}" fill="#ffd84a"/>'
            )
        add('</g>')
        for n in range(2):   # 작은 반짝
            x, y = sx + snap(rnd.uniform(-26, 26)), sy + snap(rnd.uniform(-18, 26))
            add(f'<path d="{px_path([(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)], P, x, y)}" fill="#fff" opacity="0">'
                f'{blink(.8, rnd.uniform(1.8, 2.6), -rnd.uniform(0, 2))}</path>')
    else:   # 아침/새벽/노을: 기울기를 따라 계단식으로 늘어선 옅은 빛 띠가 천천히 깜빡
        warm = "#fff6e6" if kind in ("morning", "dawn") else "#ffe2c4"
        for n, p in enumerate(polys):
            for k in range(2):
                (tx, ty), (rx, ry), (bx2, by2), (lx, ly) = p
                v = .3 + .35 * k
                x0, y0 = tx + (lx - tx) * v, ty + (ly - ty) * v
                x1 = rx + (bx2 - rx) * v
                cells = []
                for i in range(int((x1 - x0) / P) + 1):
                    cy = round(i * P * slope / P)
                    cells += [(i, cy), (i, cy + 1)]
                dur = 5 + n + k * 1.5
                add(f'<g opacity="0"><path d="{px_path(cells, P, snap(x0), snap(y0))}" fill="{warm}"/>'
                    f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {P*2};0 {P*4};0 {P*2}" calcMode="discrete" '
                    f'dur="{dur:.1f}s" repeatCount="indefinite"/>{blink(.22, dur, -k * 2)}</g>')
    if kind != "night" and rc.get("birds", True):   # 가끔 창밖을 가로지르는 도트 새
        xs = [x for p in polys for x, _ in p]
        gx0, gx1 = min(xs) - 12, max(xs) + 12
        up = [(0, 0), (-1, -1), (-2, -1), (1, -1), (2, -1), (-3, 0), (3, 0)]      # 날개 위
        dn = [(0, 0), (-1, 0), (1, 0), (-2, 1), (2, 1), (-3, 1), (3, 1)]          # 날개 아래
        fly = 4.0                                   # 창문을 지나가는 시간(초)
        cols = rc.get("bird_colors", ["#f06a9a", "#4a90d9"])   # 핑크 새, 파란 새
        for (yfrac, period, start), col in zip([(.3, 13, 2), (.55, 19, 9)], cols):   # (높이, 몇 초마다, 처음 나오는 시각)
            x0b = snap(gx0)
            y0b = snap(polys[0][0][1] + (polys[0][3][1] - polys[0][0][1]) * yfrac)
            pts = []
            for i in range(0, int((gx1 - gx0) / P) + 1, 2):
                dx = i * P
                pts.append(f"{dx} {snap(dx * slope + math.sin(i / 6) * P * 2)}")
            k = len(pts)
            keys = ";".join(f"{fly / period * j / (k - 1):.4f}" for j in range(k)) + ";1"
            vals = ";".join(pts) + ";" + pts[-1]
            add(f'<g opacity="0"><g>'
                f'<path d="{px_path(up, P, x0b, y0b)}" fill="{col}"><animate attributeName="opacity" values="1;0" dur=".4s" calcMode="discrete" repeatCount="indefinite"/></path>'
                f'<path d="{px_path(dn, P, x0b, y0b)}" fill="{col}" opacity="0"><animate attributeName="opacity" values="0;1" dur=".4s" calcMode="discrete" repeatCount="indefinite"/></path>'
                f'<animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{keys}" calcMode="discrete" dur="{period}s" begin="{start}s" repeatCount="indefinite"/></g>'
                f'<animate attributeName="opacity" values="1;0" keyTimes="0;{fly / period:.4f}" calcMode="discrete" dur="{period}s" begin="{start}s" repeatCount="indefinite"/></g>')
    add('</g>')

# ═════════════════════════════ 미니룸 ═════════════════════════════
def miniroom(d, bx, by, bw, bh, room=None):
    R = CFG["room"]
    I = CFG.get("images", {})
    room_file, minimi_file = img_path("room"), img_path("minimi")
    add(f'<clipPath id="room"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}"/></clipPath>')
    add(f'<g clip-path="url(#room)">')

    if room_file:  # 내 방 그림
        rc = CFG.get("room_image", {})
        im, crop, head_h = room
        cols = rc.get("background_colors", ["#fdf1f4", "#fdf1f4", "#fdf1f4", "#fdf1f4", "#ffffff"])
        if cols:   # 방 뒤 파스텔 그라데이션 (천천히 흐름)
            stops = "".join(f'<stop offset="{n / len(cols):.3f}" stop-color="{c}"/>' for n, c in enumerate(cols + cols[:1]))
            add(f'<linearGradient id="roombg" x1="0" y1="0" x2="1" y2=".6" spreadMethod="reflect">{stops}'
                f'<animateTransform attributeName="gradientTransform" type="translate" values="0 0;1 0;0 0" dur="16s" repeatCount="indefinite"/>'
                f'</linearGradient>')
            add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="url(#roombg)"/>')
            im2, sc2, ox, oy = ri.fit(im, crop, bw * 2, bh * 2, None)
            add(f'<image x="{bx}" y="{by}" width="{bw}" height="{bh}" href="{data_uri(im2.quantize(256, method=Image.Quantize.FASTOCTREE), "PNG", optimize=True)}"/>')
        else:
            im2, sc2, ox, oy = ri.fit(im, crop, bw * 2, bh * 2, rc.get("background", "#fdf1f4"))
            add(f'<image x="{bx}" y="{by}" width="{bw}" height="{bh}" href="{data_uri(im2, "JPEG", quality=92)}"/>')
        sc = sc2 / 2

        front = None
        mask_file = rc.get("front_mask") and os.path.join(HERE, rc["front_mask"])
        if mask_file and os.path.exists(mask_file):   # 캐릭터보다 앞에 보여야 하는 가구 (흰 부분)
            m = Image.open(mask_file).convert("L").crop(tuple(crop))
            fr_im = im.copy()
            fr_im.putalpha(Image.composite(im.split()[3], m, m))
            bb = m.getbbox()
            fr_im = fr_im.crop(bb)
            fw, fh = round(fr_im.width * sc2), round(fr_im.height * sc2)
            front = (bx + (ox + bb[0] * sc2) / 2, by + (oy + bb[1] * sc2) / 2, fw / 2, fh / 2,
                     fr_im.resize((fw, fh), Image.LANCZOS))

        def to_screen(x, y):
            return bx + ox / 2 + (x - crop[0]) * sc, by + oy / 2 + (y - crop[1]) * sc
        window_fx(rc, to_screen, ri.sky_kind(d["now"].hour))
        star_notes(rc, to_screen)
        cal = rc.get("calendar")
        if cal and cal.get("label"):
            tx, ty = to_screen(cal["x"], cal["y"])
            label = cal["label"].format(month=d["now"].month, year=d["now"].year)
            fs = max(6, head_h * 0.45)
            add(f'<text transform="matrix({sc:.4f},{sc*cal.get("slope", .5):.4f},0,{sc:.4f},{tx:.1f},{ty:.1f})" '
                f'x="{cal["width"]/2:.0f}" y="{head_h*0.78:.0f}" font-size="{fs:.0f}" font-weight="bold" fill="#c2335e" '
                f'text-anchor="middle">{esc(label)}</text>')
        bx_, by_ = rc.get("bubble_at", [cal["x"] if cal else 0, cal["y"] if cal else 0])
        foot_x, foot_y = to_screen(bx_, by_)
        foot_y += 54
        if rc.get("minimi_at"):
            foot_x, foot_y = to_screen(*rc["minimi_at"])
    else:          # 기본 도트 방
        im, an = cz.draw(d, CFG.get("room_image", {}).get("background", "#fdf1f4"))
        add(f'<image x="{bx}" y="{by}" width="{bw}" height="{bh}" style="image-rendering:pixelated" href="{data_uri(im)}"/>')
        (cx, cy), cw, chh = an["calendar"]
        label = CFG["room"].get("calendar_label", "{month}월 작업").format(month=d["now"].month, year=d["now"].year)
        add(f'<text transform="matrix(1,0.5,0,1,{bx+cx:.1f},{by+cy:.1f})" x="{cw/2:.0f}" y="{chh*0.85:.0f}" '
            f'font-size="{chh*0.8:.0f}" font-weight="bold" fill="#c2335e" text-anchor="middle">{esc(label)}</text>')
        foot_x, foot_y = bx + an["bubble"][0], by + an["bubble"][1] + 54
    # 미니미
    mh = int(I.get("minimi_height", 64))
    side = 24   # 캐릭터 오른쪽 끝 (작은 하트 위치)
    if is_anim(minimi_file):
        frames, durs = gif_frames(minimi_file, (mh * 8, mh * 2), trim=True)
        w = frames[0].width * mh / frames[0].height
        add_frames(frames, durs, foot_x - w / 2, foot_y - mh, w, mh)
        side = w / 2 + 4
        head_y = foot_y - mh
    elif minimi_file:
        im = load_image(minimi_file, (mh * 4, mh * 2))
        w = int(im.width * mh / im.height)
        add(f'<image x="{foot_x - w/2:.0f}" y="{foot_y - mh:.0f}" width="{w}" height="{mh}" href="{data_uri(im)}"/>')
        head_y = foot_y - mh
    else:
        head_y = foot_y - 54
    if room_file and front:
        fx, fy, fw, fh, fim = front
        add(f'<image x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" height="{fh:.1f}" href="{data_uri(fim)}"/>')

    # 방 전체에 떠다니는 하트
    nh = int(R.get("floating_hearts", 14))
    HEART_A = float(R.get("hearts_opacity", 0.45))
    rnd = random.Random(11)
    cols = ["#ff6f91", "#ff8fab", "#ffb3c7", "#f48fac", "#ffffff"]
    for n in range(nh):
        hx = bx + 12 + rnd.random() * (bw - 24)
        size = rnd.choice([12, 14, 16, 18, 22])
        dur = 5 + rnd.random() * 5
        begin = -rnd.random() * dur
        rise = bh * (0.55 + rnd.random() * 0.45)
        sway = rnd.choice([-1, 1]) * (6 + rnd.random() * 10)
        add(f'<text x="{hx:.0f}" y="{by + bh + 10:.0f}" font-size="{size}" fill="{rnd.choice(cols)}" '
            f'stroke="#f48fac" stroke-width="{0.6 if size > 12 else 0.3}" text-anchor="middle" opacity="0">♥'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{sway:.0f} {-rise/2:.0f};0 {-rise:.0f}" '
            f'dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;{HEART_A};{HEART_A};0" keyTimes="0;.15;.75;1" dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/></text>')
    # 떠오르는 하트
    add(f'<g font-size="13" fill="#ff6f91" text-anchor="middle">'
        f'<text x="{foot_x+side:.0f}" y="{head_y+8:.0f}">♥<animate attributeName="opacity" values="0;{HEART_A};0" dur="3s" repeatCount="indefinite"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 6;0 -10" dur="3s" repeatCount="indefinite"/></text>'
        f'<text x="{foot_x+side+10:.0f}" y="{head_y+24:.0f}" font-size="9">♥<animate attributeName="opacity" values="0;{HEART_A};0" dur="3s" begin="1.5s" repeatCount="indefinite"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 6;0 -10" dur="3s" begin="1.5s" repeatCount="indefinite"/></text></g>')
    # 말풍선
    if R.get("say"):
        say = R["say"]
    elif d["streak"] >= 7:
        say = R["say_fire"]
    elif d["today"]:
        say = R["say_today"]
    else:
        say = R["say_rest"]
    say = say.format(today=d["today"], streak=d["streak"])
    if say:
        bw_ = dwidth(say) * 6 + 22
        bx0 = int(min(foot_x + 26, bx + bw - bw_ - 6))
        top = int(head_y - 14)
        add('<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" '
            'dur="3s" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1" repeatCount="indefinite"/>')
        r_ = 11
        add(f'<path d="M{bx0+r_},{top} H{bx0+bw_-r_} A{r_},{r_} 0 0 1 {bx0+bw_-r_},{top+22} H{bx0+27} '
            f'L{bx0+7},{top+31} L{bx0+14},{top+22} H{bx0+r_} A{r_},{r_} 0 0 1 {bx0+r_},{top} Z" '
            f'fill="#fff" stroke="#f48fac" stroke-width="1.2" stroke-linejoin="round"/>')
        text(int(bx0 + bw_ / 2), top + 15, say, 11, "#e8607f", "bold", "middle")
        add("</g>")
    add("</g>")
    add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="none" stroke="#cfd6dc"/>')


def draw_counts(hd, today, total, x):
    text(x, 52, hd["today"], 10, "#666", "bold", extra='letter-spacing="1"')
    x += int(dwidth(hd["today"]) * 7.5) + 6
    text(x, 52, today, 13, "#e8443a", "bold")
    x += 9 * len(today) + 6
    text(x, 52, "|", 10, "#999", "bold")
    x += 10
    text(x, 52, hd["total"], 10, "#666", "bold", extra='letter-spacing="1"')
    x += int(dwidth(hd["total"]) * 7.5) + 6
    text(x, 52, total, 13, "#333", "bold")


# ═════════════════════════════ 전체 레이아웃 ═════════════════════════════
def prepare_room(d):
    f = img_path("room")
    if not f:
        return None, 320
    rc = CFG.get("room_image", {})
    room = ri.render(f, rc, d)
    return room, int(rc.get("box_height", round(436 * room[0].height / room[0].width)))


def build(d):
    C = CFG
    pf = C["profile"]
    room, rh = prepare_room(d)
    D = rh - 226          # 방 그림이 길면 그만큼 전체를 늘린다
    gb = C["guestbook"]
    lines = []
    for p in gb.get("pinned", []):   # ["글", "이름"] 또는 ["글"] 또는 "글"
        p = [p] if isinstance(p, str) else list(p)
        m, w = (p + ["", ""])[:2]
        lines.append(gb["line"].format(msg=m, who=w) if w else m)
    lines += [gb["line"].format(msg=clip(m, 46), who=w) for m, w in d.get("guests", [])]
    lines = lines[:int(gb.get("show", 3))] or [gb["empty"]]
    E = (len(lines) - 1) * 22   # 방명록 줄 수만큼 아래로 늘린다
    H = 600 + D + E
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">')
    add('<defs>'
        '<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">'
        '<rect width="14" height="14" fill="#f3eef0"/><circle cx="3" cy="3" r="1.4" fill="#f7cfdc"/>'
        '<circle cx="10" cy="10" r="1.4" fill="#d7e6f3"/></pattern>'
        '<pattern id="check" width="16" height="16" patternUnits="userSpaceOnUse">'
        '<rect width="16" height="16" fill="#fff5f8"/><rect width="8" height="8" fill="#ffeaf0"/><rect x="8" y="8" width="8" height="8" fill="#ffeaf0"/></pattern>'
        '<linearGradient id="ring" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/>'
        '<stop offset=".5" stop-color="#c9ced3"/><stop offset="1" stop-color="#8f969d"/></linearGradient>'
        f'<linearGradient id="tab" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BTN[0]}"/>'
        f'<stop offset="1" stop-color="{BTN[1]}"/></linearGradient>'
        '<pattern id="pinkdots" width="12" height="12" patternUnits="userSpaceOnUse">'
        '<rect width="12" height="12" fill="#ffe6ee"/><rect x="2" y="2" width="3" height="3" fill="#ffc4d6"/>'
        '<rect x="8" y="8" width="3" height="3" fill="#ffd3e0"/></pattern>'
        '<clipPath id="photo"><rect x="62" y="130" width="212" height="196"/></clipPath>'
        '</defs>')
    add(f'<rect width="{W}" height="{H}" rx="18" fill="url(#dots)"/>')
    add(f'<rect x="12" y="12" width="814" height="{576+D+E}" rx="18" fill="#ffffff" stroke="#b9b9b9" stroke-width="2"/>')
    add(f'<rect x="22" y="22" width="794" height="{556+D+E}" rx="14" fill="none" stroke="#8f8f8f" stroke-width="1.5" stroke-dasharray="5 4"/>')
    add(f'<rect x="34" y="66" width="770" height="{500+D+E}" rx="14" fill="#e6e9ec"/>')

    ty = 92
    for n, t in enumerate(C["tabs"]["items"][:9]):
        active = n == 0
        add(f'<path d="M800,{ty} h66 a8,8 0 0 1 8,8 v24 a8,8 0 0 1 -8,8 h-66 z" fill="{"#ffffff" if active else "url(#tab)"}" '
            f'stroke="{"#9aa" if active else BTN[2]}"/>')
        text(838, ty + 25, t, 13 if dwidth(t) <= 6 else 11, "#222" if active else "#ffffff", "bold", "middle")
        ty += 46

    # 헤더
    hd = C["header"]
    today, total = str(d["today"]), str(d["year_total"])
    x = 46
    if hd.get("show", True):
        draw_counts(hd, today, total, x)
    title_size = 22 if dwidth(pf["title"]) <= 22 else max(14, int(22 * 22 / dwidth(pf["title"])))
    text(318, 53, pf["title"], title_size, "#d63d74", "bold", extra='letter-spacing="1"')
    text(796, 52, pf["url_text"], 11, "#555", anchor="end")

    # 왼쪽 페이지
    m = C["mood"]
    mood = m["fixed"] or (m["fire"] if d["streak"] >= 7 else m["coding"] if d["today"] else m["rest"])
    add(f'<rect x="46" y="78" width="244" height="{476+D+E}" rx="12" fill="#fff" stroke="#c6cbd0"/>')
    add('<rect x="62" y="94" width="212" height="26" fill="#fff" stroke="#cfd6dc"/>')
    text(70, 112, m["label"], 10, "#e0578a", "bold", extra='letter-spacing="1"')
    text(76 + int(dwidth(m["label"]) * 7), 112, "♥ " + mood, 13, "#e8443a", "bold")
    add('<rect x="252" y="100" width="14" height="14" fill="#fff" stroke="#aaa"/><path d="M255,105 h8 l-4,5 z" fill="#888"/>')
    photo = img_path("profile")
    I = C.get("images", {})
    if is_anim(photo):
        # 움직이는 GIF: 프레임을 하나씩 SVG 애니메이션으로 바꿔서 넣는다 (깃허브에서도 움직임)
        if I.get("profile_bg", "dots") == "dots":
            add('<rect x="62" y="130" width="212" height="196" fill="url(#pinkdots)"/>')
        frames, durs = gif_frames(photo, (424, 392))
        sc = float(I.get("profile_scale", 1.0))
        w_, h_ = 212 * sc, 196 * sc
        x_, y_ = 62 + (212 - w_) / 2, 130 + (196 - h_)
        add('<g clip-path="url(#photo)">')
        add_frames(frames, durs, x_, y_, w_, h_)
        add("</g>")
    elif photo:
        if I.get("profile_bg", "dots") == "dots":
            add('<rect x="62" y="130" width="212" height="196" fill="url(#pinkdots)"/>')
        im = load_image(photo, (636, 588))
        focus = {"left": "xMinYMid", "right": "xMaxYMid", "top": "xMidYMin", "bottom": "xMidYMax"}.get(
            C.get("images", {}).get("profile_focus", ""), "xMidYMid")
        add(f'<image x="62" y="130" width="212" height="196" preserveAspectRatio="{focus} slice" clip-path="url(#photo)" '
            f'href="{data_uri(im, "PNG", optimize=True) if im.getextrema()[3][0] < 255 else data_uri(im.convert("RGB"), "JPEG", quality=90)}"/>')
    else:
        add('<rect x="62" y="130" width="212" height="196" fill="url(#check)"/>')
        add('<ellipse cx="168" cy="314" rx="62" ry="7" fill="#f6cfdc"/>')
        add(px.sprite_rects(168 - 84, 136, 7, px.SPROUT_BUNNY, px.BPAL))
    add('<rect x="62" y="130" width="212" height="196" fill="none" stroke="#dde2e6"/>')
    for n, line in enumerate(pf["intro"][:4]):
        text(168, 366 + n * 22, line, 15, "#e0679a", anchor="middle")
    add(f'<line x1="62" y1="{476+D+E}" x2="274" y2="{476+D+E}" stroke="#cfd6dc"/>')
    text(64, 470 + D + E, C["left"]["menu"], 10, "#3a3a3a", "bold")
    text(274, 470 + D + E, d["now"].strftime(C["left"]["updated"]), 9, "#999", anchor="end")
    text(64, 512 + D + E, pf["nickname"], 15, "#222", "bold")
    if pf.get("gender"):
        nx = 70 + int(dwidth(pf["nickname"]) * 8.5)
        add(f'<rect x="{nx}" y="{499+D+E}" width="16" height="16" rx="8" fill="#fff" stroke="#e8695f"/>')
        text(nx + 8, 512 + D + E, pf["gender"], 11, "#e8695f", "bold", "middle")
    text(64, 534 + D + E, pf["contact"], 12, "#e8873a")

    for y in (170, 200, 430 + D + E, 460 + D + E):
        add(f'<rect x="276" y="{y}" width="56" height="13" rx="6.5" fill="url(#ring)" stroke="#7d848b"/>')

    # 오른쪽 페이지
    add(f'<rect x="316" y="78" width="480" height="{476+D+E}" rx="12" fill="#fff" stroke="#c6cbd0"/>')
    add(f'<rect x="778" y="90" width="12" height="{452+D+E}" fill="#eef1f3" stroke="#d5dadf"/>'
        '<rect x="779" y="104" width="10" height="70" fill="#d5dbe0"/>'
        f'<path d="M781,99 l3,-4 l3,4 z M781,{533+D+E} l3,4 l3,-4 z" fill="#9aa"/>')
    nw = C["news"]
    text(332, 104, nw["title"], 14, "#e0578a", "bold")
    add('<line x1="332" y1="112" x2="560" y2="112" stroke="#cfd6dc"/>')
    news = d["news"] or [("commit", nw["empty"])]
    for n, (kind, msg) in enumerate(news[:4]):
        y = 132 + n * 21
        tag = nw.get("tag_" + kind, kind)
        add(f'<rect x="332" y="{y - 13}" width="36" height="17" rx="2" fill="{TAGCOL.get(kind, "#ec7fa9")}"/>')
        text(350, y, tag, 11 if dwidth(tag) <= 4 else 9, "#fff", "bold", "middle")
        text(375, y, clip(msg, 30), 13, "#333")
    st = C["stats"]
    stats = [(st["repos"], d["repos"]), (st["stars"], d["stars"]), (st["year"], d["year_total"]),
             (st["streak"], st["streak_value"].format(n=d["streak"]))]
    for n, (name, val) in enumerate(stats):
        cx = 578 + (n % 2) * 100
        y = 134 + (n // 2) * 32
        text(cx, y, name, 13, "#444")
        text(cx + 7 * dwidth(name) + 6, y, str(val), 12, "#d63d74", "bold")
        add(f'<line x1="{cx}" y1="{y + 10}" x2="{cx + 92}" y2="{y + 10}" stroke="#bbb" stroke-dasharray="2 2"/>')
    add('<line x1="578" y1="118" x2="770" y2="118" stroke="#bbb" stroke-dasharray="2 2"/>')

    rm = C["room"]
    x = 332
    for n, name in enumerate(rm["menu"]):
        if n:
            text(x, 222, "|", 12, "#bbb")
            x += 12
        text(x, 222, name, 13, "#e0578a" if n == rm.get("active", 1) else "#999", "bold")
        x += int(sum(13 if ord(ch) > 0x2E80 else 7.6 for ch in name)) + 8
    text(764, 222, rm["note"], 15, "#e0578a", "bold", "end")
    miniroom(d, 332, 232, 436, rh, room)
    text(332, 476 + D, rm["links"], 11, "#555")
    if rm["button"]:
        bw_ = dwidth(rm["button"]) * 6 + 12
        add(f'<rect x="{768-bw_}" y="{464+D}" width="{bw_}" height="17" rx="2" fill="#bfc5ca"/>')
        text(768 - bw_ / 2, 476 + D, rm["button"], 10, "#fff", "bold", "middle")

    text(332, 506 + D, gb["title"], 14, "#e0578a", "bold")
    add(f'<line x1="332" y1="{514+D}" x2="768" y2="{514+D}" stroke="#cfd6dc"/>')
    for n, line in enumerate(lines):
        y = 536 + D + n * 22
        text(336, y, "·  " + clip(line, 70), 12, "#555")
        add(f'<line x1="332" y1="{y+9}" x2="768" y2="{y+9}" stroke="#ccc" stroke-dasharray="2 2"/>')
    add("</svg>")


# ═════════════════════════════ BGM 플레이어 ═════════════════════════════
def bgm_title(url):
    """유튜브 링크에서 영상 제목 가져오기 (실패하면 빈 글자)"""
    try:
        q = urllib.parse.urlencode({"url": url, "format": "json"})
        with urllib.request.urlopen("https://www.youtube.com/oembed?" + q, timeout=10) as r:
            return json.load(r).get("title", "")
    except Exception:
        return ""


def make_bgm():
    B = CFG.get("bgm", {})
    url = B.get("url", "").strip()
    readme = os.path.join(HERE, "README.md")
    block = ""
    if url:
        title = B.get("title") or bgm_title(url) or "My BGM"
        label = B.get("label", "BGM")
        W, H = 460, 58
        cw = dwidth(title) * 7.2
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
             '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/>'
             '<stop offset="1" stop-color="#ffe3ec"/></linearGradient>'
             f'<clipPath id="c"><rect x="96" y="8" width="{W-170}" height="22"/></clipPath></defs>',
             f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="url(#g)" stroke="#f48fac" stroke-width="1.5"/>',
             # 재생 버튼
             '<circle cx="30" cy="29" r="17" fill="#ff8fab" stroke="#e0607f"/>'
             '<path d="M25,20 L38,29 L25,38 Z" fill="#fff"/>',
             f'<rect x="56" y="11" width="34" height="16" rx="8" fill="#e0578a"/>'
             f'<text x="73" y="23" font-size="10" font-weight="bold" fill="#fff" text-anchor="middle">{esc(label)}</text>',
             # 흐르는 제목
             f'<g clip-path="url(#c)"><text x="{W-74}" y="24" font-size="13" font-weight="bold" fill="#c2335e">♪ {esc(title)}'
             f'<animateTransform attributeName="transform" type="translate" values="0 0;{-(W-170+cw+30):.0f} 0" '
             f'dur="{max(8, (W-170+cw)/40):.1f}s" repeatCount="indefinite"/></text></g>',
             # 진행 막대
             f'<rect x="56" y="38" width="{W-130}" height="6" rx="3" fill="#ffd0dd"/>'
             f'<rect x="56" y="38" width="0" height="6" rx="3" fill="#ff6f91">'
             f'<animate attributeName="width" values="0;{W-130}" dur="90s" repeatCount="indefinite"/></rect>']
        # 이퀄라이저
        for n, (lo, hi, du) in enumerate([(4, 18, .9), (8, 22, .7), (3, 14, 1.1), (6, 20, .8), (4, 16, 1.0)]):
            x = W - 62 + n * 9
            o.append(f'<rect x="{x}" y="{44-hi}" width="6" height="{hi}" rx="1" fill="#ff8fab">'
                     f'<animate attributeName="height" values="{lo};{hi};{lo}" dur="{du}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="y" values="{44-lo};{44-hi};{44-lo}" dur="{du}s" repeatCount="indefinite"/></rect>')
        o.append(f'<text x="{W-40}" y="54" font-size="8" fill="#e0607f" text-anchor="middle">{esc(B.get("hint", "click ▶ play"))}</text>')
        o.append('</svg>')
        with open(os.path.join(HERE, "assets", "bgm.svg"), "w", encoding="utf-8") as f:
            f.write("".join(o))
        block = f'<a href="{esc(url)}"><img src="./assets/bgm.svg" alt="BGM {esc(title)}"></a>\n\n'
    if os.path.exists(readme):
        txt = open(readme, encoding="utf-8").read()
        a, b = "<!-- BGM -->", "<!-- /BGM -->"
        if a in txt and b in txt:
            new = txt[:txt.index(a) + len(a)] + "\n" + block + txt[txt.index(b):]
            if new != txt:
                open(readme, "w", encoding="utf-8").write(new)


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if "--demo" in sys.argv or not token:
        if "--demo" not in sys.argv:
            print("GITHUB_TOKEN 이 없어서 예시 데이터로 그립니다.")
        data = demo()
    else:
        data = fetch(CFG["profile"]["login"], token)
    build(summarize(data))
    os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
    path = os.path.join(HERE, "assets", "minihompy.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("saved:", path, f"({os.path.getsize(path)//1024} KB)")
    make_bgm()
    for name, label in CFG["buttons"].items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="110" height="34" viewBox="0 0 110 34" font-family="{FONT}">'
               f'<defs><linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BTN[0]}"/>'
               f'<stop offset="1" stop-color="{BTN[1]}"/></linearGradient></defs>'
               f'<rect x="1" y="1" width="108" height="32" rx="8" fill="url(#t)" stroke="{BTN[2]}"/>'
               f'<text x="55" y="22" font-size="13" font-weight="bold" fill="#fff" text-anchor="middle">{esc(label)}</text></svg>')
        with open(os.path.join(HERE, "assets", f"btn_{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)


if __name__ == "__main__":
    main()
