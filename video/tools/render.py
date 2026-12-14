import math, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SP = '/tmp/claude-0/s/268168036118/scratchpad'
SRC = f'{SP}/dl/video.bin'
OUT = sys.argv[1] if len(sys.argv) > 1 else f'{SP}/out.mp4'
PREVIEW = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
W, H, FPS, DUR = 1080, 1920, 30, 29.6

F = lambda fam, w, st, s: ImageFont.truetype(f'{SP}/fonts/{fam}-{w}-{st}.ttf', s)
SERIF_I = lambda s: F('cormorant-garamond', 600, 'italic', s)
SERIF = lambda s: F('cormorant-garamond', 600, 'normal', s)
SANS = lambda s: F('montserrat', 600, 'normal', s)
SANS_B = lambda s: F('montserrat', 700, 'normal', s)
SANS_M = lambda s: F('montserrat', 500, 'normal', s)

CREAM = (255, 246, 240)
GOLD = (233, 196, 160)
GOLD2 = (246, 214, 180)
ROSE = (240, 170, 180)
PLUM = (52, 20, 40)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ---------- drawing helpers ----------
def tracked(draw, xy, text, font, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + spacing


def tracked_len(draw, text, font, spacing):
    return sum(draw.textlength(c, font=font) for c in text) + spacing * (len(text) - 1)


def card(w, h, r=44, alpha=165, border=True):
    pad = 40
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 10, pad + w, pad + h + 10), r, fill=(20, 5, 15, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(sh)
    # vertical gradient plum glass
    g = Image.new('RGBA', (w, h))
    gd = ImageDraw.Draw(g)
    for yy in range(h):
        t = yy / h
        c = (int(70 - 22 * t), int(28 - 10 * t), int(52 - 14 * t), alpha)
        gd.line([(0, yy), (w, yy)], fill=c)
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    g.putalpha(Image.fromarray((np.array(m) * (alpha / 255)).astype(np.uint8)))
    im.alpha_composite(g, (pad, pad))
    if border:
        ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w - 1, pad + h - 1), r, outline=GOLD + (200,), width=2)
    return im, pad


def glow_text(text, font, fill, glow=(255, 210, 200), gr=14, spacing=0):
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    tw = tracked_len(d0, text, font, spacing) if spacing else d0.textlength(text, font=font)
    asc, desc = font.getmetrics()
    pad = gr * 3
    im = Image.new('RGBA', (int(tw) + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
    gl = Image.new('RGBA', im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    if spacing:
        tracked(gd, (pad, pad), text, font, glow + (200,), spacing)
    else:
        gd.text((pad, pad), text, font=font, fill=glow + (200,))
    gl = gl.filter(ImageFilter.GaussianBlur(gr))
    im.alpha_composite(gl)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    if spacing:
        tracked(sd, (pad, pad + 3), text, font, (40, 10, 25, 150), spacing)
    else:
        sd.text((pad, pad + 3), text, font=font, fill=(40, 10, 25, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(im)
    if spacing:
        tracked(d, (pad, pad), text, font, fill, spacing)
    else:
        d.text((pad, pad), text, font=font, fill=fill)
    return im, pad


def sparkle(size, color=(255, 240, 225)):
    s = size * 4
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    pts = []
    for i in range(8):
        a = i * math.pi / 4
        r = size * 1.2 if i % 2 == 0 else size * 0.22
        pts.append((c + r * math.cos(a - math.pi / 2), c + r * math.sin(a - math.pi / 2)))
    halo = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((c - size * .6, c - size * .6, c + size * .6, c + size * .6), fill=color + (200,))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(size * .5)))
    d.polygon(pts, fill=color + (255,))
    return im


def check_badge(r=34):
    s = r * 2 + 30
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    gl = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((15, 15, 15 + 2 * r, 15 + 2 * r), fill=GOLD + (160,))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.ellipse((15, 15, 15 + 2 * r, 15 + 2 * r), fill=(236, 200, 166, 255))
    d.ellipse((19, 19, 11 + 2 * r, 11 + 2 * r), outline=(255, 236, 214, 255), width=2)
    c = 15 + r
    d.line([(c - r * .42, c + r * .02), (c - r * .1, c + r * .34), (c + r * .45, c - r * .3)], fill=PLUM + (255,), width=7, joint='curve')
    return im


def capillary_icon(sz=150):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = sz / 2
    d.ellipse((4, 4, sz - 4, sz - 4), outline=GOLD + (230,), width=3)
    rnd = random.Random(7)

    def branch(x, y, a, ln, w, depth):
        if depth == 0 or ln < 6:
            return
        x2, y2 = x + ln * math.cos(a), y + ln * math.sin(a)
        if (x2 - c) ** 2 + (y2 - c) ** 2 > (c - 14) ** 2:
            return
        d.line([(x, y), (x2, y2)], fill=ROSE + (255,), width=max(1, int(w)))
        for da in (-0.5, 0.45):
            branch(x2, y2, a + da + rnd.uniform(-.15, .15), ln * .72, w * .7, depth - 1)

    for k in range(5):
        branch(c, c, k * 2 * math.pi / 5 - math.pi / 2, sz * .2, 5, 5)
    d.ellipse((c - 9, c - 9, c + 9, c + 9), fill=GOLD2 + (255,))
    return im


def crown_icon(sz=150):
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, sz - 4, sz - 4), outline=GOLD + (230,), width=3)
    x0, x1, yb, yt = sz * .24, sz * .76, sz * .66, sz * .34
    pts = [(x0, yb), (x0, yt + 10), (sz * .37, sz * .5), (sz * .5, yt - 4), (sz * .63, sz * .5), (x1, yt + 10), (x1, yb)]
    d.polygon(pts, fill=GOLD2 + (255,))
    d.rectangle((x0, yb + 5, x1, yb + 14), fill=GOLD2 + (255,))
    for px, py in [(x0, yt + 8), (sz * .5, yt - 6), (x1, yt + 8)]:
        d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=ROSE + (255,))
    # cocktail drops
    for i, px in enumerate([sz * .4, sz * .5, sz * .6]):
        d.ellipse((px - 4, sz * .56, px + 4, sz * .56 + 8), fill=PLUM + (255,))
    return im


def text_img(text, font, fill, shadow=True):
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    tw = int(d0.textlength(text, font=font)) + 20
    a, ds = font.getmetrics()
    im = Image.new('RGBA', (tw, a + ds + 20), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((10, 13), text, font=font, fill=(30, 8, 20, 170))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    ImageDraw.Draw(im).text((10, 10), text, font=font, fill=fill)
    return im


# ---------- element timeline ----------
class El:
    def __init__(self, img, x, y, t0, t1, fin=.6, fout=.45, dy=40, scale_in=False):
        self.img, self.x, self.y, self.t0, self.t1 = img, x, y, t0, t1
        self.fin, self.fout, self.dy, self.scale_in = fin, fout, dy, scale_in


ELS = []


def add(img, x, y, t0, t1, **kw):
    if x == 'c':
        x = (W - img.width) // 2
    ELS.append(El(img, x, y, t0, t1, **kw))


def subtitle(parts, y, t0, t1, word_step=0.12):
    """parts: list of (text, color). Bottom pill + word-by-word reveal."""
    font = SANS(50)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    words = []
    for txt, col in parts:
        for w_ in txt.split(' '):
            if w_:
                words.append((w_, col))
    # wrap to max width
    maxw, sp = 880, d0.textlength(' ', font=font)
    lines, cur, cw = [], [], 0
    for w_, col in words:
        wl = d0.textlength(w_, font=font)
        if cur and cw + sp + wl > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + wl
        cur.append((w_, col, wl))
    lines.append((cur, cw))
    lh = 72
    bw = int(max(l[1] for l in lines)) + 90
    bh = lh * len(lines) + 46
    bg, pad = card(bw, bh, r=36, alpha=150, border=False)
    bx = (W - bg.width) // 2
    add(bg, bx, y - pad, t0, t1, dy=20)
    k = 0
    for li, (ln, lw) in enumerate(lines):
        x = (W - lw) / 2
        for w_, col, wl in ln:
            add(text_img(w_, font, col), int(x) - 10, y + 18 + li * lh - 10, t0 + .15 + k * word_step, t1, fin=.35, dy=14)
            x += wl + sp
            k += 1


def label(text, y, t0, t1, size=30, color=GOLD, sp=9):
    f = SANS_B(size)
    im, pad = glow_text(text, f, color, glow=(120, 50, 70), gr=8, spacing=sp)
    add(im, 'c', y - pad, t0, t1)


def heading(text, y, t0, t1, size=110, color=CREAM, font=None):
    im, pad = glow_text(text, font or SERIF_I(size), color, glow=(255, 190, 190), gr=16)
    add(im, 'c', y - pad, t0, t1, dy=50)
    return im.width - 2 * pad


def divider(y, t0, t1, w=260):
    im = Image.new('RGBA', (w + 60, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(w):
        a = int(230 * math.sin(math.pi * i / w))
        d.point((30 + i, 20), fill=GOLD + (a,))
        d.point((30 + i, 21), fill=GOLD + (a // 2,))
    im.alpha_composite(sparkle(9), (30 + w // 2 - 18, 2))
    add(im, 'c', y - 20, t0, t1)


# ===== SCENE 0 : hook (0 - 4.6) =====
T0, T1 = 0.2, 4.6
label('СҰЛУЛЫҚ ҚҰПИЯСЫ', 250, T0, T1)
heading('Менің процедурам', 300, T0 + .25, T1)
divider(455, T0 + .6, T1)
subtitle([('Сіздер әрдайым менен сұрайсыздар:', CREAM), ('«Қандай процедура жасатасың?»', GOLD2)], 1330, T0 + .4, T1, word_step=.16)

# ===== SCENE 1 : capillary (4.6 - 11.0) =====
T0, T1 = 4.8, 11.0
cw, ch = 900, 330
c1, pad = card(cw, ch)
cx = (W - c1.width) // 2
add(c1, cx, 200 - pad, T0, T1, dy=50)
add(capillary_icon(170), cx + pad + 40, 200 + 80, T0 + .3, T1)
d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
for txt, f, col, yy, dt in [('1-ҚАДАМ', SANS_B(30), GOLD, 238, .35),
                           ('Капилляр', SERIF_I(92), CREAM, 270, .5),
                           ('терапия', SERIF_I(92), CREAM, 352, .6)]:
    if txt == '1-ҚАДАМ':
        im, p = glow_text(txt, f, col, glow=(120, 50, 70), gr=6, spacing=8)
    else:
        im, p = glow_text(txt, f, col, glow=(255, 190, 190), gr=12)
    add(im, cx + pad + 250 - p, yy - p, T0 + dt, T1)
pill = Image.new('RGBA', (300, 64), (0, 0, 0, 0))
pd = ImageDraw.Draw(pill)
pd.rounded_rectangle((0, 0, 299, 63), 32, fill=(236, 200, 166, 255))
tracked(pd, ((300 - tracked_len(pd, 'ANTI-AGE', SANS_B(30), 6)) / 2, 13), 'ANTI-AGE', SANS_B(30), PLUM, 6)
add(pill, cx + pad + cw - 340, 200 + ch - 100, T0 + .8, T1, scale_in=True)
subtitle([('Алдымен бетіме', CREAM), ('anti-age капилляр терапиясын', GOLD2), ('жасаймын', CREAM)], 1330, T0 + .3, T1)

# ===== SCENE 2 : one week wait (11.0 - 15.2) =====
T0, T1 = 11.1, 15.2
cw, ch = 900, 340
c2, pad = card(cw, ch)
cx = (W - c2.width) // 2
add(c2, cx, 200 - pad, T0, T1, dy=50)
im, p = glow_text('КҮТУ КЕЗЕҢІ', SANS_B(30), GOLD, glow=(120, 50, 70), gr=6, spacing=8)
add(im, 'c', 236 - p, T0 + .2, T1)
im, p = glow_text('1 апта', SERIF_I(110), CREAM, glow=(255, 190, 190), gr=14)
add(im, 'c', 262 - p, T0 + .3, T1)
# 7-day timeline
x0, x1, ty = 160, 920, 445
base = Image.new('RGBA', (W, 80), (0, 0, 0, 0))
bd = ImageDraw.Draw(base)
bd.line([(x0, 40), (x1, 40)], fill=(255, 246, 240, 90), width=3)
for i in range(7):
    xx = x0 + i * (x1 - x0) / 6
    bd.ellipse((xx - 11, 29, xx + 11, 51), outline=(255, 246, 240, 150), width=2)
add(base, 0, ty - 40, T0 + .4, T1, dy=0)
for i in range(7):
    xx = x0 + i * (x1 - x0) / 6
    dot = Image.new('RGBA', (90, 120), (0, 0, 0, 0))
    g = Image.new('RGBA', dot.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((27, 22, 63, 58), fill=GOLD + (200,))
    dot.alpha_composite(g.filter(ImageFilter.GaussianBlur(7)))
    dd = ImageDraw.Draw(dot)
    dd.ellipse((33, 28, 57, 52), fill=GOLD2 + (255,))
    tt = str(i + 1)
    f = SANS_M(26)
    dd.text((45 - dd.textlength(tt, font=f) / 2, 66), tt, font=f, fill=CREAM + (230,))
    add(dot, int(xx - 45), ty - 40, T0 + .7 + i * .33, T1, fin=.3, dy=0, scale_in=True)
    if i < 6:
        seg = Image.new('RGBA', (int((x1 - x0) / 6), 6), GOLD2 + (255,))
        add(seg, int(xx), ty - 3, T0 + .85 + i * .33, T1, fin=.3, dy=0)
subtitle([('Бір апта', GOLD2), ('күткеннен кейін…', CREAM)], 1330, T0 + .3, T1)

# ===== SCENE 3 : royal cocktail (15.2 - 21.6) =====
T0, T1 = 15.3, 21.6
cw, ch = 900, 360
c3, pad = card(cw, ch)
cx = (W - c3.width) // 2
add(c3, cx, 190 - pad, T0, T1, dy=50)
add(crown_icon(170), cx + pad + 40, 190 + 70, T0 + .3, T1, scale_in=True)
for txt, f, col, yy, dt, kind in [('2-ҚАДАМ', SANS_B(30), GOLD, 226, .35, 'l'),
                                 ('Королевский', SERIF_I(84), CREAM, 256, .5, 'h'),
                                 ('коктейль', SERIF_I(84), CREAM, 332, .6, 'h')]:
    if kind == 'l':
        im, p = glow_text(txt, f, col, glow=(120, 50, 70), gr=6, spacing=8)
    else:
        im, p = glow_text(txt, f, col, glow=(255, 190, 190), gr=12)
    add(im, cx + pad + 250 - p, yy - p, T0 + dt, T1)
# Italian badge
ib = Image.new('RGBA', (470, 60), (0, 0, 0, 0))
idr = ImageDraw.Draw(ib)
for k, colr in enumerate([(0, 146, 70), (255, 255, 255), (206, 43, 55)]):
    idr.rounded_rectangle((k * 18, 14, k * 18 + 16, 46), 3, fill=colr + (255,))
idr.text((68, 12), 'Итальяндық препараттар', font=SANS_M(30), fill=GOLD2 + (255,))
add(ib, cx + pad + 250, 190 + ch - 90, T0 + .9, T1)
subtitle([('Содан кейін', CREAM), ('итальяндық препараттармен', GOLD2), ('«Королевский коктейль»', GOLD2), ('процедурасын саламын', CREAM)], 1300, T0 + .3, T1, word_step=.13)

# ===== SCENE 4 : results (21.6 - 27.6) =====
T0, T1 = 21.7, 27.6
items = ['Бет тартылады', 'Тері жылтырайды', 'Әжімдер жазылады', 'Тері жарқырап, әдемі көрінеді']
cw, ch = 900, 480
c4, pad = card(cw, ch, alpha=175)
cx = (W - c4.width) // 2
cy = 1200
add(c4, cx, cy - pad, T0, T1, dy=60)
im, p = glow_text('НӘТИЖЕ', SANS_B(30), GOLD, glow=(120, 50, 70), gr=6, spacing=10)
add(im, 'c', cy + 30 - p, T0 + .2, T1)
im, p = glow_text('Процедурадан кейін', SERIF_I(80), CREAM, glow=(255, 190, 190), gr=12)
add(im, 'c', cy + 62 - p, T0 + .3, T1)
for i, it in enumerate(items):
    yy = cy + 180 + i * 72
    b = check_badge(24)
    add(b, cx + pad + 60, yy - 15, T0 + .8 + i * .55, T1, fin=.35, dy=0, scale_in=True)
    add(text_img(it, SANS(42), CREAM), cx + pad + 60 + b.width + 10, yy - 6, T0 + .9 + i * .55, T1, fin=.4, dy=0)

# ===== SCENE 5 : CTA (27.6 - end) =====
T0, T1 = 27.7, 40
heading('Жарқыраған тері', 1210, T0, T1, size=96)
cta = Image.new('RGBA', (720, 110), (0, 0, 0, 0))
cd = ImageDraw.Draw(cta)
cd.rounded_rectangle((0, 0, 719, 109), 55, fill=(236, 200, 166, 255))
t = 'ПРОЦЕДУРАҒА ЖАЗЫЛУ'
f = SANS_B(36)
tracked(cd, ((720 - tracked_len(cd, t, f, 4)) / 2, 33), t, f, PLUM, 4)
add(cta, 'c', 1360, T0 + .4, T1, scale_in=True)
add(text_img('Директке жазыңыз', SANS_M(38), CREAM), 'c', 1500, T0 + .7, T1)

# ---------- sparkles ----------
rnd = random.Random(3)
SPR = [sparkle(s) for s in (6, 9, 13, 18)]
SPARKS = []
for _ in range(26):
    SPARKS.append(dict(x=rnd.uniform(60, W - 60), y=rnd.uniform(150, 1750), s=rnd.randrange(4),
                       ph=rnd.uniform(0, 6.28), sp=rnd.uniform(1.2, 2.6), drift=rnd.uniform(8, 25)))


def spark_level(t):
    # light shimmer always, bloom during results/CTA
    base = .25
    if 21.6 < t:
        base = .25 + .75 * ease((t - 21.6) / .8)
    return base


# ---------- frame compositor ----------
def frame(t):
    can = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lvl = spark_level(t)
    for s in SPARKS:
        a = (0.5 + 0.5 * math.sin(t * s['sp'] + s['ph'])) ** 3 * lvl
        if a < .03:
            continue
        im = SPR[s['s']]
        alp = im.getchannel('A').point(lambda v, a=a: int(v * a))
        im2 = im.copy(); im2.putalpha(alp)
        can.alpha_composite(im2, (int(s['x'] - im.width / 2), int((s['y'] - t * s['drift'] - im.height / 2) % (H - im.height))))
    for e in ELS:
        if t < e.t0 or t > e.t1:
            continue
        pin = ease((t - e.t0) / e.fin)
        pout = ease((e.t1 - t) / e.fout)
        a = min(pin, pout)
        if a <= 0.01:
            continue
        img = e.img
        x, y = e.x, e.y + int(e.dy * (1 - pin)) - int(e.dy * .5 * (1 - pout))
        if e.scale_in and pin < 1:
            sc = .6 + .4 * pin + .08 * math.sin(pin * math.pi)
            nw, nh = max(1, int(img.width * sc)), max(1, int(img.height * sc))
            x += (img.width - nw) // 2
            y += (img.height - nh) // 2
            img = img.resize((nw, nh), Image.BILINEAR)
        if a < .995:
            img = img.copy()
            img.putalpha(img.getchannel('A').point(lambda v, a=a: int(v * a)))
        can.alpha_composite(img, (int(x), int(y))) if x >= 0 and y >= 0 else can.paste(img, (int(x), int(y)), img)
    return can


GRADE = ("eq=contrast=1.04:brightness=0.025:saturation=1.08:gamma_r=1.02:gamma_b=0.99,"
         "split[a][b];[b]gblur=sigma=28[bl];[a][bl]blend=all_mode=screen:all_opacity=0.12,"
         "vignette=PI/7")

if PREVIEW:
    for t in PREVIEW:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', SRC, '-frames:v', '1',
                        '-filter_complex', GRADE,
                        f'{SP}/prev_bg.png'], check=True)
        bg = Image.open(f'{SP}/prev_bg.png').convert('RGBA').resize((W, H))
        bg.alpha_composite(frame(t))
        bg.convert('RGB').resize((540, 960)).save(f'{SP}/prev_{t:05.1f}.jpg', quality=88)
    sys.exit()

n = int(DUR * FPS)
cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-i', SRC,
       '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
       '-filter_complex', f'[0:v]fps={FPS},scale={W}:{H},format=yuv420p,{GRADE}[bg];[bg][1:v]overlay=0:0:format=auto,'
                          f'fade=t=in:st=0:d=0.4,fade=t=out:st={DUR-0.5}:d=0.5,format=yuv420p[v];'
                          f'[0:a:0]afade=t=in:d=0.3,afade=t=out:st={DUR-0.6}:d=0.6[a]',
       '-map', '[v]', '-map', '[a]', '-t', str(DUR),
       '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(n):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close()
p.wait()
print('done', p.returncode)
