import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = sys.argv[1]
OUT = sys.argv[2]
SFX = sys.argv[3]
W, H, FPS = 1080, 1920, 30
DUR = 19.26
NF = int(DUR * FPS)

FD = "/usr/share/fonts/opentype/inter/"
def F(name, size): return ImageFont.truetype(FD + name, size)
SERIF_I = "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"

GOLD = [(252, 238, 196), (224, 186, 108), (246, 222, 160)]
WHITE = (255, 251, 244)

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def eo_back(x, s=1.4):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def prog(t, t0, d): return clamp((t - t0) / d)

def text_mask(text, font, track=0):
    asc, desc = font.getmetrics()
    w = int(sum(font.getlength(c) + track for c in text) - track + 8)
    img = Image.new("L", (max(w, 1), asc + desc + 8), 0)
    d = ImageDraw.Draw(img); x = 4
    for c in text:
        d.text((x, 4), c, font=font, fill=255); x += font.getlength(c) + track
    return img

def colorize(mask, color):
    img = Image.new("RGBA", mask.size, color + (0,)); img.putalpha(mask); return img

def gold_fill(mask):
    w, h = mask.size
    y = np.linspace(0, 1, h)[:, None]
    c0, c1, c2 = [np.array(c, float) for c in GOLD]
    top = c0 + (c1 - c0) * np.clip(y / 0.6, 0, 1)
    col = np.where(y < 0.6, top, c1 + (c2 - c1) * np.clip((y - 0.6) / 0.4, 0, 1))
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = np.broadcast_to(col[:, None, :], (h, w, 3)).astype(np.uint8)
    arr[..., 3] = np.array(mask)
    return Image.fromarray(arr, "RGBA")

def with_shadow(img, blur=6, alpha=110, off=(0, 3)):
    pad = blur * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    sh.paste((10, 6, 2, 255), (pad + off[0], pad + off[1]), a)
    sh.putalpha(Image.eval(sh.getchannel("A"), lambda v: v)); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(sh); out.alpha_composite(img, (pad, pad))
    return out, pad

def panel_bg(w, h, r, fill=(24, 17, 12, 120), border=(232, 196, 120, 150), bw=2):
    S = 2
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], r * S, fill=fill)
    # soft inner top highlight
    hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle([0, 0, w * S - 1, h * S - 1], r * S, fill=(255, 245, 225, 26))
    grad = Image.linear_gradient("L").resize(img.size).point(lambda v: 255 - v)
    hl.putalpha(Image.composite(hl.getchannel("A"), Image.new("L", img.size, 0), grad))
    img.alpha_composite(hl)
    d.rounded_rectangle([bw, bw, w * S - 1 - bw, h * S - 1 - bw], r * S - bw, outline=border, width=bw * S)
    return img.resize((w, h), Image.LANCZOS)

def set_alpha(img, a):
    if a >= 0.999: return img
    out = img.copy(); out.putalpha(img.getchannel("A").point(lambda v: int(v * a))); return out

def star4(d, cx, cy, r, fill, thin=0.22):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * thin
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)

def sparkle_layer(size, t, seeds, color=(255, 240, 200)):
    img = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for (x, y, r, ph, sp) in seeds:
        k = 0.5 + 0.5 * math.sin(t * sp + ph)
        k = k ** 3
        if k < 0.05: continue
        star4(d, x, y, r * (0.5 + 0.5 * k), color + (int(235 * k),))
        d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(255, 255, 255, int(255 * k)))
    return img

# ---------------- Panel A : Royal cocktail plaque ----------------
AW, AH = 920, 340
AX, AY = (W - AW) // 2, 118
A_T0, A_T1 = 1.55, 8.7

def draw_crown(size, S=4):
    w, h = size
    img = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(img)
    s = lambda x, y: (x * w * S, y * h * S)
    d.polygon([s(0.06, 0.82), s(0.06, 0.38), s(0.28, 0.62), s(0.5, 0.18), s(0.72, 0.62), s(0.94, 0.38), s(0.94, 0.82)], fill=255)
    d.rounded_rectangle([*s(0.06, 0.86), *s(0.94, 0.98)], int(0.04 * h * S), fill=255)
    for cx, cy in [(0.06, 0.32), (0.5, 0.12), (0.94, 0.32)]:
        rr = 0.07 * h * S; x, y = s(cx, cy); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    for cx in (0.3, 0.5, 0.7):
        rr = 0.045 * h * S; x, y = s(cx, 0.72); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=0)
    return gold_fill(img.resize((w, h), Image.LANCZOS))

A_bg = panel_bg(AW, AH, 44)
A_crown = draw_crown((74, 58))
A_title_mask = text_mask("Королевский коктейль", ImageFont.truetype(SERIF_I, 92))
A_title = gold_fill(A_title_mask)
A_title_s, A_title_pad = with_shadow(A_title, blur=8, alpha=120)
A_sub1 = colorize(text_mask("БІР САЛҒАННАН-АҚ", F("Inter-Medium.otf", 34), track=7), WHITE)
A_sub2 = colorize(text_mask("күшті эффект береді", F("Inter-Light.otf", 46), track=1), WHITE)
A_sub1_s, A_sub1_pad = with_shadow(A_sub1, 5, 90)
A_sub2_s, A_sub2_pad = with_shadow(A_sub2, 5, 90)
random.seed(3)
A_seeds = [(random.uniform(30, AW - 30), random.uniform(20, AH - 20), random.uniform(7, 14), random.uniform(0, 6.28), random.uniform(3, 6)) for _ in range(10)]

def shimmer(img_mask_alpha, pos):
    # diagonal light band that moves across text; pos in [-0.3, 1.3]
    w, h = img_mask_alpha.size
    xx = np.arange(w)[None, :] + np.arange(h)[:, None] * 0.45
    c = pos * (w + h * 0.45)
    band = np.exp(-((xx - c) / 38.0) ** 2)
    a = np.array(img_mask_alpha, float) / 255 * band * 210
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = 255; arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")

def render_A(t):
    if t < A_T0 or t > A_T1: return None
    pin = prog(t, A_T0, 0.7); pout = prog(t, A_T1 - 0.55, 0.55)
    alpha = eo_cubic(pin) * (1 - eo_cubic(pout))
    if alpha <= 0.01: return None
    layer = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    layer.alpha_composite(A_bg)
    # crown
    pc = eo_back(prog(t, A_T0 + 0.25, 0.6))
    if pc > 0:
        cw = max(1, int(A_crown.width * pc)); ch = max(1, int(A_crown.height * pc))
        cr = A_crown.resize((cw, ch), Image.LANCZOS)
        layer.alpha_composite(set_alpha(cr, clamp(pc)), ((AW - cw) // 2, 30 + (A_crown.height - ch) // 2))
    # title: wipe reveal from left
    pt = eo_cubic(prog(t, A_T0 + 0.45, 0.9))
    if pt > 0:
        tt = A_title_s.copy()
        cut = int(tt.width * pt)
        m = Image.new("L", tt.size, 0); ImageDraw.Draw(m).rectangle([0, 0, cut, tt.height], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(14))
        tt.putalpha(Image.composite(tt.getchannel("A"), Image.new("L", tt.size, 0), m))
        tx = (AW - tt.width) // 2; ty = 92 - A_title_pad
        layer.alpha_composite(tt, (tx, ty))
        # shimmer passes
        for s0 in (A_T0 + 1.5, A_T0 + 4.2):
            ps = prog(t, s0, 1.1)
            if 0 < ps < 1:
                sh = shimmer(A_title_mask, -0.2 + 1.4 * ps)
                layer.alpha_composite(sh, ((AW - sh.width) // 2, 92))
    # divider
    pd = eo_cubic(prog(t, A_T0 + 1.0, 0.8))
    if pd > 0:
        dl = int(300 * pd); d = ImageDraw.Draw(layer)
        cx, cy = AW // 2, 214
        d.line([cx - dl, cy, cx + dl, cy], fill=(232, 196, 120, 170), width=2)
        star4(d, cx, cy, 9 * pd, (246, 222, 160, 230))
    # subtitle lines
    for img, pad, y0, st in ((A_sub1_s, A_sub1_pad, 232, A_T0 + 1.25), (A_sub2_s, A_sub2_pad, 272, A_T0 + 1.5)):
        ps = eo_cubic(prog(t, st, 0.6))
        if ps > 0:
            layer.alpha_composite(set_alpha(img, ps), ((AW - img.width) // 2, int(y0 - pad + 14 * (1 - ps))))
    layer.alpha_composite(sparkle_layer((AW, AH), t, A_seeds))
    # whole-panel scale-in
    sc = 0.9 + 0.1 * eo_back(pin, 1.2)
    if sc < 0.999:
        nw, nh = int(AW * sc), int(AH * sc)
        layer = layer.resize((nw, nh), Image.BILINEAR)
    layer = set_alpha(layer, alpha)
    return layer, (AX + (AW - layer.width) // 2, AY + (AH - layer.height) // 2 - int(20 * (1 - eo_cubic(pin))))

# ---------------- Panel B : infographic ----------------
BW, BH = 880, 432
BX, BY = (W - BW) // 2, 1052
B_T0, B_T1 = 9.35, 14.55
B_bg = panel_bg(BW, BH, 38)
B_head = gold_fill(text_mask("1 ПРОЦЕДУРАДАН КЕЙІНГІ НӘТИЖЕ", F("Inter-SemiBold.otf", 28), track=5))
ROWS = [("Жарқырау", 0.95, "star"), ("Ылғалдану", 0.90, "drop"), ("Серпімділік", 0.86, "lift"), ("Біркелкі реңк", 0.88, "tone")]
LBL_F = F("Inter-Regular.otf", 38)

def icon(kind, size=64, S=4):
    s = size * S
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse([3 * S, 3 * S, s - 3 * S, s - 3 * S], outline=(232, 196, 120, 230), width=2 * S, fill=(232, 196, 120, 34))
    g = (250, 228, 170, 255); c = s / 2
    if kind == "star":
        star4(d, c, c, s * 0.26, g, 0.3); star4(d, c + s * 0.2, c - s * 0.18, s * 0.08, g, 0.3)
    elif kind == "drop":
        r = s * 0.15
        d.ellipse([c - r, c - r + s * 0.06, c + r, c + r + s * 0.06], fill=g)
        d.polygon([(c - r * 0.93, c + s * 0.02), (c, c - s * 0.24), (c + r * 0.93, c + s * 0.02)], fill=g)
    elif kind == "lift":
        for k, yy in enumerate((0.08, -0.08)):
            y = c + s * yy
            d.line([(c - s * 0.17, y + s * 0.09), (c, y - s * 0.06), (c + s * 0.17, y + s * 0.09)], fill=g, width=int(s * 0.055), joint="curve")
    elif kind == "tone":
        r = s * 0.2
        d.ellipse([c - r, c - r, c + r, c + r], outline=g, width=int(s * 0.04))
        d.pieslice([c - r, c - r, c + r, c + r], 90, 270, fill=g)
    return img.resize((size, size), Image.LANCZOS)

B_icons = [icon(k) for _, _, k in ROWS]
B_lbls = [with_shadow(colorize(text_mask(n, LBL_F, 1), WHITE), 4, 90) for n, _, _ in ROWS]
ROW_T = [B_T0 + 0.55 + i * 0.42 for i in range(4)]
BAR_X0, BAR_X1 = 470, 820

def bar_img(frac, w, h=12):
    S = 2; img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], h * S // 2, fill=(255, 255, 255, 46))
    fw = int(w * S * frac)
    if fw > h * S:
        fill = Image.new("L", (w * S, h * S), 0)
        ImageDraw.Draw(fill).rounded_rectangle([0, 0, fw - 1, h * S - 1], h * S // 2, fill=255)
        gx = np.linspace(0, 1, w * S)[None, :]
        c0, c1 = np.array((205, 160, 85.)), np.array((252, 236, 190.))
        col = (c0 + (c1 - c0) * gx[..., None]).repeat(h * S, 0)
        arr = np.zeros((h * S, w * S, 4), np.uint8); arr[..., :3] = col.astype(np.uint8); arr[..., 3] = np.array(fill)
        img.alpha_composite(Image.fromarray(arr, "RGBA"))
    return img.resize((w, h), Image.LANCZOS)

def render_B(t):
    if t < B_T0 or t > B_T1: return None
    pin = prog(t, B_T0, 0.6); pout = prog(t, B_T1 - 0.5, 0.5)
    alpha = eo_cubic(pin) * (1 - eo_cubic(pout))
    if alpha <= 0.01: return None
    layer = Image.new("RGBA", (BW, BH), (0, 0, 0, 0)); layer.alpha_composite(B_bg)
    ph = eo_cubic(prog(t, B_T0 + 0.2, 0.6))
    layer.alpha_composite(set_alpha(B_head, ph), ((BW - B_head.width) // 2, 30))
    d = ImageDraw.Draw(layer)
    hl = int(330 * ph); d.line([BW // 2 - hl, 80, BW // 2 + hl, 80], fill=(232, 196, 120, 120), width=1)
    for i, (name, val, _) in enumerate(ROWS):
        pr = prog(t, ROW_T[i], 0.5)
        if pr <= 0: continue
        y = 104 + i * 78
        a = eo_cubic(pr); dx = int(-26 * (1 - a))
        sc = eo_back(pr, 2.0)
        ic = B_icons[i]
        if sc < 0.999 or sc > 1.001:
            s2 = max(1, int(64 * sc)); ic = ic.resize((s2, s2), Image.LANCZOS)
        layer.alpha_composite(set_alpha(ic, clamp(a)), (40 + (64 - ic.width) // 2, y + (64 - ic.height) // 2))
        lbl, pad = B_lbls[i]
        layer.alpha_composite(set_alpha(lbl, a), (128 - pad + dx, y + 4 - pad))
        fb = eo_cubic(prog(t, ROW_T[i] + 0.2, 1.1)) * val
        bw = BAR_X1 - BAR_X0
        layer.alpha_composite(set_alpha(bar_img(fb, bw), a), (BAR_X0, y + 26))
        if fb > 0.02:
            gx = BAR_X0 + int(bw * fb); gy = y + 32
            glow = 0.6 + 0.4 * math.sin(t * 6 + i)
            star4(d, gx, gy, 12 * glow, (255, 246, 220, int(230 * a)), 0.25)
    sc = 0.93 + 0.07 * eo_back(pin, 1.2)
    if sc < 0.999:
        layer = layer.resize((int(BW * sc), int(BH * sc)), Image.BILINEAR)
    layer = set_alpha(layer, alpha)
    return layer, (BX + (BW - layer.width) // 2, BY + (BH - layer.height) // 2 + int(24 * (1 - eo_cubic(pin))))

# ---------------- Panel C : next step badge ----------------
CW, CH = 760, 150
CX, CY = (W - CW) // 2, 130
C_T0, C_T1 = 14.7, DUR + 1
C_bg = panel_bg(CW, CH, 75)
def calendar(size=72, S=4):
    s = size * S; img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    g = (246, 222, 160, 255)
    d.rounded_rectangle([s * .12, s * .2, s * .88, s * .88], s * .1, outline=g, width=int(s * .05))
    d.rectangle([s * .12, s * .2, s * .88, s * .36], fill=g)
    for x in (.32, .68): d.rounded_rectangle([s * x - s * .035, s * .1, s * x + s * .035, s * .28], s * .03, fill=g)
    f = ImageFont.truetype(FD + "Inter-SemiBold.otf", int(s * .34))
    d.text((s * .5, s * .63), "14", font=f, fill=g, anchor="mm")
    return img.resize((size, size), Image.LANCZOS)
C_cal = calendar()
C_l1 = gold_fill(text_mask("КЕЛЕСІ ҚАДАМ", F("Inter-SemiBold.otf", 24), track=5))
C_l2, C_l2pad = with_shadow(colorize(text_mask("Коррекция — 14 күннен кейін", F("Inter-Regular.otf", 40)), WHITE), 4, 90)
random.seed(9)
C_seeds = [(random.uniform(20, CW - 20), random.uniform(15, CH - 15), random.uniform(6, 10), random.uniform(0, 6.28), random.uniform(3, 6)) for _ in range(6)]

def render_C(t):
    if t < C_T0: return None
    pin = prog(t, C_T0, 0.6); a = eo_cubic(pin)
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); layer.alpha_composite(C_bg)
    pc = eo_back(prog(t, C_T0 + 0.15, 0.55), 2.0)
    if pc > 0:
        s2 = max(1, int(72 * pc)); cal = C_cal.resize((s2, s2), Image.LANCZOS)
        layer.alpha_composite(set_alpha(cal, clamp(pc)), (46 + (72 - s2) // 2, (CH - s2) // 2))
    p1 = eo_cubic(prog(t, C_T0 + 0.3, 0.5)); p2 = eo_cubic(prog(t, C_T0 + 0.45, 0.6))
    layer.alpha_composite(set_alpha(C_l1, p1), (150 + int(-20 * (1 - p1)), 30))
    layer.alpha_composite(set_alpha(C_l2, p2), (150 - C_l2pad + int(-20 * (1 - p2)), 64 - C_l2pad))
    layer.alpha_composite(sparkle_layer((CW, CH), t, C_seeds))
    sc = 0.9 + 0.1 * eo_back(pin, 1.2)
    if sc < 0.999: layer = layer.resize((int(CW * sc), int(CH * sc)), Image.BILINEAR)
    layer = set_alpha(layer, a)
    return layer, (CX + (CW - layer.width) // 2, CY + (CH - layer.height) // 2 - int(18 * (1 - a)))

# ---------------- Subtitles : delicate pill, word-by-word fade ----------------
SUBS = [
    (0.05, 2.80, [("Қазір", 0.05), ("пациентімізге", 0.92), ("«Королевский", 1.74), ("коктейль»", 2.36)]),
    (2.84, 6.15, [("және", 2.84), ("ботокс", 3.40), ("фулфейс", 4.00), ("процедурасын", 4.44), ("салдық.", 5.20)]),
    (6.20, 9.30, [("Процедурадан", 6.20), ("кейін", 6.90), ("қалай", 8.12), ("екен?", 8.60)]),
    (9.58, 13.60, [("Өте", 9.58), ("керемет!", 10.62), ("Жылтырап", 11.56), ("тұр", 11.98)]),
    (14.74, 17.40, [("Енді", 14.74), ("14", 15.12), ("күннен", 15.40), ("кейін", 15.75), ("коррекцияға", 16.10), ("келесіз.", 16.74)]),
]
SUB_F = F("Inter-Light.otf", 46)
SUB_SPACE = SUB_F.getlength(" ")
SUB_CY = 1588
SUB_MAXW = 860

def layout_sub(words):
    imgs = [colorize(text_mask(w, SUB_F, 0.5), WHITE) for w, _ in words]
    lines, cur, cw = [], [], 0
    for i, im in enumerate(imgs):
        ww = im.width - 8
        if cur and cw + SUB_SPACE + ww > SUB_MAXW:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (SUB_SPACE if cur else 0) + ww; cur.append(i)
    lines.append((cur, cw))
    lh = 60; pw = int(max(c for _, c in lines) + 72); ph = int(lh * len(lines) + 34)
    pos = {}
    for li, (idx, lw) in enumerate(lines):
        x = (pw - lw) / 2 - 4
        for i in idx:
            pos[i] = (int(x), 13 + li * lh); x += imgs[i].width - 8 + SUB_SPACE
    bg = panel_bg(pw, ph, min(ph // 2, 40), fill=(20, 14, 10, 92), border=(236, 205, 140, 95), bw=1)
    return imgs, pos, bg

SUB_L = [(t0, t1, words, layout_sub(words)) for t0, t1, words in SUBS]

def render_subs(t):
    out = []
    for t0, t1, words, (imgs, pos, bg) in SUB_L:
        if t < t0 - 0.05 or t > t1 + 0.35: continue
        pin = eo_cubic(prog(t, t0 - 0.05, 0.35)); pout = eo_cubic(prog(t, t1, 0.35))
        a = pin * (1 - pout)
        if a <= 0.01: continue
        layer = bg.copy()
        for i, (w, wt) in enumerate(words):
            pw = eo_cubic(prog(t, wt - 0.08, 0.32))
            if pw <= 0: continue
            layer.alpha_composite(set_alpha(imgs[i], pw * 0.97), (pos[i][0], pos[i][1] + int(8 * (1 - pw))))
        layer = set_alpha(layer, a)
        out.append((layer, ((W - layer.width) // 2, SUB_CY - layer.height // 2 + int(10 * (1 - pin)))))
    return out

# ---------------- SFX synthesis ----------------
SR = 48000
sfx = np.zeros((int((DUR + 2) * SR), 2))
rng = np.random.default_rng(1)

def add(t, sig, pan=0.0, g=1.0):
    i = int(t * SR); n = min(len(sig), len(sfx) - i)
    if n <= 0: return
    l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
    sfx[i:i + n, 0] += sig[:n] * l * g; sfx[i:i + n, 1] += sig[:n] * r * g

def bell(f, dur=1.6, decay=3.0):
    tt = np.arange(int(dur * SR)) / SR
    env = (1 - np.exp(-tt * 400)) * np.exp(-tt * decay)
    return env * (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.0 * tt) * np.exp(-tt * 3) + 0.12 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 6))

def pop(f, dur=0.22):
    tt = np.arange(int(dur * SR)) / SR
    fr = f * (1 + 0.8 * np.exp(-tt * 60)); ph = 2 * np.pi * np.cumsum(fr) / SR
    return (1 - np.exp(-tt * 900)) * np.exp(-tt * 22) * np.sin(ph)

def whoosh(dur=0.7, up=True):
    n = int(dur * SR); noise = rng.standard_normal(n)
    tt = np.linspace(0, 1, n)
    cut = (0.02 + 0.18 * (tt if up else 1 - tt))
    out = np.zeros(n); y = 0.0
    for i in range(n):
        y += cut[i] * (noise[i] - y); out[i] = y
    out -= np.convolve(out, np.ones(40) / 40, "same")  # remove rumble
    return out * np.sin(np.pi * tt) ** 2 / (np.abs(out).max() + 1e-9)

def sparkle_run(t, notes, step=0.055, g=0.5):
    for k, f in enumerate(notes):
        add(t + k * step, bell(f, 0.9, 7.0), pan=rng.uniform(-0.6, 0.6), g=g * (0.9 ** k))

PENTA = [1567.98, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0, 3520.0]
# Panel A: whoosh + magic sparkle + soft chord
add(A_T0 - 0.15, whoosh(0.75), g=0.25)
sparkle_run(A_T0 + 0.25, PENTA, 0.05, 0.32)
for f in (523.25, 659.25, 783.99):
    add(A_T0 + 0.45, bell(f, 2.2, 1.8), g=0.22)
add(A_T0 + 1.6, bell(2637.0, 1.0, 5), pan=0.4, g=0.18)   # shimmer tinkle
add(A_T0 + 4.3, bell(3136.0, 1.0, 5), pan=-0.4, g=0.16)
add(A_T1 - 0.6, whoosh(0.55, up=False), g=0.13)
# Panel B: whoosh + rising soft pops for each row
add(B_T0 - 0.1, whoosh(0.6), g=0.22)
for i, rt in enumerate(ROW_T):
    add(rt, pop(520 * (1.12246 ** (i * 2))), g=0.42)
    add(rt + 0.02, bell(1046.5 * (1.12246 ** (i * 2)), 0.6, 8), g=0.10)
sparkle_run(ROW_T[-1] + 0.9, PENTA[2:], 0.06, 0.22)
add(B_T1 - 0.55, whoosh(0.5, up=False), g=0.12)
# Panel C: two-note ding
add(C_T0 + 0.1, bell(1318.5, 1.6, 3.5), g=0.30)
add(C_T0 + 0.26, bell(1760.0, 1.8, 3.0), g=0.30)
sparkle_run(DUR - 1.3, PENTA[::-1][:5], 0.06, 0.16)

# gentle reverb (a few feedback delays)
wet = np.zeros_like(sfx)
for dl, fb in ((0.031, 0.5), (0.047, 0.45), (0.071, 0.4), (0.113, 0.3)):
    d = int(dl * SR); buf = sfx.copy()
    for k in range(1, 6):
        if d * k >= len(sfx): break
        wet[d * k:] += buf[:-d * k] * (fb ** k) * 0.25
sfx = sfx + wet
sfx *= (10 ** (-17 / 20)) / np.abs(sfx).max()   # peak ~ -17 dBFS: soft under the voice
pcm = (np.clip(sfx[:int(DUR * SR)], -1, 1) * 32767).astype(np.int16)
with wave.open(SFX, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
print("sfx written", flush=True)

# ---------------- render ----------------
cmd = ["ffmpeg", "-v", "error", "-y", "-i", SRC,
       "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", SFX,
       "-filter_complex",
       f"[0:v]fps={FPS},scale={W}:{H},setsar=1[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v];"
       "[0:a:0]aresample=48000[va];[va][2:a]amix=inputs=2:normalize=0:duration=first[a]",
       "-map", "[v]", "-map", "[a]", "-t", str(DUR),
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
for fi in range(NF):
    t = fi / FPS
    frame = blank.copy()
    for r in (render_A(t), render_B(t), render_C(t)):
        if r: frame.alpha_composite(r[0], (max(0, r[1][0]), max(0, r[1][1])))
    for lay, xy in render_subs(t):
        frame.alpha_composite(lay, xy)
    p.stdin.write(frame.tobytes())
    if fi % 60 == 0: print("frame", fi, "/", NF, flush=True)
p.stdin.close(); p.wait()
print("done", p.returncode)
