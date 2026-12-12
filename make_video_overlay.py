import math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 15.18
N = int(DUR * FPS)
SRC, OUT = sys.argv[1], sys.argv[2]
PREVIEW = len(sys.argv) > 3

BLUE = (0, 175, 202)
GOLD = (254, 197, 12)
NAVY = (6, 38, 66)
WHITE = (255, 255, 255)
FD = "/usr/share/fonts/opentype/inter/"


def font(sz, w="Bold", disp=True):
    return ImageFont.truetype(FD + ("InterDisplay-" if disp else "Inter-") + w + ".otf", sz)


# ---------------------------------------------------------------- flag
def make_flag(fw):
    S = 4  # supersample
    w, h = fw * S, fw * S // 2
    im = Image.new("RGBA", (w, h), BLUE + (255,))
    d = ImageDraw.Draw(im)
    u = w / 800.0
    # sun
    cx, cy = 430 * u, 165 * u
    for i in range(32):
        a = 2 * math.pi * i / 32
        r1, r2, sw = 72 * u, 112 * u, 0.06
        p = [(cx + r1 * math.cos(a - sw), cy + r1 * math.sin(a - sw)),
             (cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
             (cx + r1 * math.cos(a + sw), cy + r1 * math.sin(a + sw))]
        d.polygon(p, fill=GOLD)
    d.ellipse([cx - 62 * u, cy - 62 * u, cx + 62 * u, cy + 62 * u], fill=GOLD)
    # steppe eagle (stylised)
    ex, ey = cx, 300 * u
    rw = [(8, -10), (40, -24), (80, -34), (125, -40), (165, -38), (178, -30),
          (160, -22), (170, -14), (148, -10), (156, -2), (132, 0), (138, 8),
          (110, 6), (80, 12), (40, 14), (12, 18)]
    lw = [(-x, y) for x, y in reversed(rw)]
    body = rw + [(10, 40), (20, 62), (0, 52), (-20, 62), (-10, 40)] + lw
    d.polygon([(ex + x * u, ey + y * u) for x, y in body], fill=GOLD)
    d.ellipse([ex - 22 * u, ey - 44 * u, ex + 10 * u, ey - 10 * u], fill=GOLD)
    d.polygon([(ex - 20 * u, ey - 34 * u), (ex - 40 * u, ey - 26 * u), (ex - 20 * u, ey - 20 * u)], fill=GOLD)
    # national ornament ("qoshqar muiiz") on hoist side
    ox = 45 * u
    d.line([(ox, 10 * u), (ox, h - 10 * u)], fill=GOLD, width=int(5 * u))
    seg = h / 9
    for k in range(9):
        yc = seg * (k + 0.5)
        for sgn in (-1, 1):
            for rr, th in ((22, 6), (12, 5)):
                bb = [ox + sgn * 4 * u - rr * u + sgn * rr * u, yc - rr * u,
                      ox + sgn * 4 * u + rr * u + sgn * rr * u, yc + rr * u]
                start, end = (180, 450) if sgn > 0 else (90, 360)
                d.arc(bb, start, end, fill=GOLD, width=int(th * u))
        d.ellipse([ox - 7 * u, yc - 7 * u, ox + 7 * u, yc + 7 * u], fill=GOLD)
    return im.resize((fw, fw // 2), Image.LANCZOS)


def wave(flag, t, amp, wl=None, speed=5.0):
    a = np.asarray(flag).astype(np.float32)
    h, w = a.shape[:2]
    wl = wl or w * 0.7
    A = int(math.ceil(amp)) + 1
    out = np.zeros((h + 2 * A, w, 4), np.float32)
    for x in range(w):
        ph = 2 * math.pi * x / wl - speed * t
        k = x / w
        dy = amp * k * math.sin(ph)
        shade = 1 + 0.22 * k * math.cos(ph)
        y0 = int(round(A + dy))
        col = a[:, x].copy()
        col[:, :3] *= shade
        out[y0:y0 + h, x] = col
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- helpers
def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def env(t, a, b, fi=0.45, fo=0.35):
    """0..1 visibility of a segment [a,b]"""
    if t < a or t > b:
        return 0.0
    return min(ease((t - a) / fi), ease((b - t) / fo))


def with_alpha(im, k):
    if k >= 0.999:
        return im
    r, g, b, a = im.split()
    a = a.point(lambda v: int(v * k))
    return Image.merge("RGBA", (r, g, b, a))


def text_c(d, xy, s, f, fill, sw=0, sf=(0, 0, 0)):
    d.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=sf)


def card(w, h, title, accent=GOLD):
    S = 2
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20, 30, w * S - 20, h * S - 10], 60, fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([16, 16, w * S - 16, h * S - 16], 56, fill=NAVY + (215,), outline=accent + (255,), width=5)
    # header strip
    d.rounded_rectangle([16, 16, w * S - 16, 16 + 120 * S // 2 * 2], 56, fill=BLUE + (235,))
    d.rectangle([16, 16 + 60 * S, w * S - 16, 16 + 120 * S // 2 * 2], fill=BLUE + (235,))
    d.line([16, 16 + 120 * S, w * S - 16, 16 + 120 * S], fill=accent, width=5)
    d.text((60 * S, 16 + 60 * S), title, font=font(44 * S, "Black"), fill=WHITE, anchor="lm")
    return im.resize((w, h), Image.LANCZOS)


def sun_icon(sz):
    S = 4
    im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = sz * S / 2
    for i in range(16):
        a = 2 * math.pi * i / 16
        d.line([(c + c * 0.55 * math.cos(a), c + c * 0.55 * math.sin(a)),
                (c + c * 0.95 * math.cos(a), c + c * 0.95 * math.sin(a))], fill=GOLD, width=3 * S)
    d.ellipse([c * 0.55, c * 0.55, c * 1.45, c * 1.45], fill=GOLD)
    return im.resize((sz, sz), Image.LANCZOS)


# ---------------------------------------------------------------- static assets
FLAG_BIG = make_flag(760)
FLAG_SMALL = make_flag(210)
icon_flag = make_flag(110)
SUN = sun_icon(84)

# card 1: flag facts
C1 = card(960, 520, "МЕМЛЕКЕТТІК ТУ")
d = ImageDraw.Draw(C1)
rows = [("Қабылданған күні", "4 маусым 1992 ж."),
        ("Авторы", "Шәкен Ниязбеков"),
        ("Пішіні", "тікбұрыш, 1 : 2"),
        ("Түстері", "көгілдір  +  алтын")]
for i, (k, v) in enumerate(rows):
    y = 170 + i * 84
    d.ellipse([52, y - 9, 70, y + 9], fill=GOLD)
    d.text((92, y), k, font=font(34, "Medium", False), fill=(190, 225, 235), anchor="lm")
    d.text((912, y), v, font=font(38, "Bold"), fill=WHITE, anchor="rm")
    if i < 3:
        d.line([92, y + 42, 912, y + 42], fill=(255, 255, 255, 50), width=2)
for i, c in enumerate([BLUE, GOLD]):
    pass

# card 2: symbolism
C2 = card(960, 600, "ТУ НЕНІ БІЛДІРЕДІ?")
d = ImageDraw.Draw(C2)
sym = [("sky", "Көгілдір түс", "ашық аспан, бейбітшілік, бірлік"),
       ("sun", "Күн · 32 шұғыла", "өмір, молшылық, береке"),
       ("eagle", "Қыран бүркіт", "еркіндік, биік мақсат, қуат"),
       ("orn", "Ою-өрнек", "қошқар мүйіз — ұлттық мәдениет")]
for i, (ic, k, v) in enumerate(sym):
    y = 190 + i * 102
    box = [48, y - 40, 128, y + 40]
    if ic == "sky":
        d.rounded_rectangle(box, 16, fill=BLUE, outline=WHITE, width=3)
    elif ic == "sun":
        C2.alpha_composite(SUN.resize((80, 80)), (48, y - 40))
    elif ic == "eagle":
        crop = FLAG_BIG.crop((230, 220, 530, 380)).resize((80, 43), Image.LANCZOS)
        d.rounded_rectangle(box, 16, fill=BLUE)
        C2.alpha_composite(crop, (48, y - 21))
    else:
        crop = FLAG_BIG.crop((0, 0, 100, 100)).resize((80, 80), Image.LANCZOS)
        m = Image.new("L", (80, 80), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, 79, 79], 16, fill=255)
        C2.paste(crop, (48, y - 40), m)
    d.text((152, y - 18), k, font=font(38, "Bold"), fill=GOLD, anchor="lm")
    d.text((152, y + 22), v, font=font(30, "Medium", False), fill=WHITE, anchor="lm")

# card 3: timeline
C3 = card(960, 600, "ТӘУЕЛСІЗДІК ЖОЛЫ")
d = ImageDraw.Draw(C3)
tl = [("16.12.1986", "Желтоқсан көтерілісі"),
      ("16.12.1991", "Тәуелсіздік туралы заң"),
      ("02.03.1992", "БҰҰ-ға мүше болдық"),
      ("04.06.1992", "Ту мен Елтаңба қабылданды")]
d.line([110, 185, 110, 185 + 3 * 102], fill=GOLD, width=6)
for i, (dt, ev) in enumerate(tl):
    y = 185 + i * 102
    d.ellipse([92, y - 18, 128, y + 18], fill=GOLD, outline=WHITE, width=4)
    d.text((158, y - 18), dt, font=font(40, "Black"), fill=GOLD, anchor="lm")
    d.text((158, y + 22), ev, font=font(32, "Medium", False), fill=WHITE, anchor="lm")

CARDS = [(C1, 2.9, 6.1), (C2, 6.1, 9.3), (C3, 9.3, 12.3)]

SUBS = [
    (0.2, 3.0, "Шымкент мереке қарсаңында көк туға оранды"),
    (3.0, 6.1, "Көк байрағымыз — тәуелсіздігіміздің айбыны"),
    (6.1, 9.3, "Тәуелсіздік — ата-бабадан қалған аманат"),
    (9.3, 12.3, "Ұрпағымыз бейбіт аспан астында өссін!"),
    (12.3, 15.15, "Тәуелсіздік күні құтты болсын, ағайын!"),
]
SUBF = font(44, "Bold")


def sub_img(s):
    tw = SUBF.getbbox(s)[2]
    if tw > 960:
        words = s.split()
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            m = max(SUBF.getbbox(a)[2], SUBF.getbbox(b)[2])
            if best is None or m < best[0]:
                best = (m, a + "\n" + b)
        s = best[1]
    lines = s.split("\n")
    tw = max(SUBF.getbbox(l)[2] for l in lines)
    lh = 60
    im = Image.new("RGBA", (tw + 80, lh * len(lines) + 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 26, fill=(0, 0, 0, 150))
    d.rectangle([0, 14, 8, im.height - 14], fill=GOLD)
    for i, l in enumerate(lines):
        d.text((im.width // 2, 18 + lh * i + lh // 2), l, font=SUBF, fill=WHITE, anchor="mm",
               stroke_width=2, stroke_fill=(0, 0, 0))
    return im


SUBIMG = [(a, b, sub_img(s)) for a, b, s in SUBS]

# top header gradient
grad = np.zeros((420, W, 4), np.uint8)
grad[..., 0:3] = NAVY
grad[..., 3] = (np.linspace(200, 0, 420) ** 1.0).astype(np.uint8)[:, None]
TOPGRAD = Image.fromarray(grad, "RGBA")
bgrad = np.zeros((520, W, 4), np.uint8)
bgrad[..., 3] = np.linspace(0, 170, 520).astype(np.uint8)[:, None]
BOTGRAD = Image.fromarray(bgrad, "RGBA")


def ornament_strip(w):
    im = Image.new("RGBA", (w, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([0, 2, w, 2], fill=GOLD, width=3)
    d.line([0, 32, w, 32], fill=GOLD, width=3)
    for x in range(0, w + 40, 40):
        d.arc([x - 14, 5, x + 2, 21], 180, 450, fill=GOLD, width=3)
        d.arc([x - 2, 13, x + 14, 29], 0, 270, fill=GOLD, width=3)
    return im


ORN = ornament_strip(W)

rng = np.random.default_rng(7)
SPARK = [(rng.uniform(0, W), rng.uniform(-200, H), rng.uniform(3, 8), rng.uniform(80, 220), rng.uniform(0, 6))
         for _ in range(70)]


def frame(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fr)

    big_intro = env(t, 0.0, 2.9, 0.01, 0.45)
    big_final = env(t, 12.3, DUR + 1, 0.5, 0.1)
    head = max(0.0, 1 - max(big_intro, big_final)) if 0.0 < t else 0
    head = env(t, 2.5, 12.6, 0.5, 0.35)

    # ---------- header (persistent)
    if head > 0:
        fr.alpha_composite(with_alpha(TOPGRAD, head))
        fw = wave(FLAG_SMALL, t, 6, speed=6)
        fr.alpha_composite(with_alpha(fw, head), (46, 70))
        hd = Image.new("RGBA", (760, 200), (0, 0, 0, 0))
        hdd = ImageDraw.Draw(hd)
        hdd.text((0, 46), "16 ЖЕЛТОҚСАН", font=font(66, "Black"), fill=GOLD, anchor="lm",
                 stroke_width=3, stroke_fill=NAVY)
        hdd.text((2, 112), "ТӘУЕЛСІЗДІК КҮНІ", font=font(44, "Bold"), fill=WHITE, anchor="lm",
                 stroke_width=3, stroke_fill=NAVY)
        hdd.text((2, 160), "1991 — 2026  ·  35 жыл", font=font(32, "SemiBold", False), fill=(210, 240, 250),
                 anchor="lm", stroke_width=2, stroke_fill=NAVY)
        off = int((1 - ease((t - 2.5) / 0.6)) * 60)
        fr.alpha_composite(with_alpha(hd, head), (290 + off, 62))

    # ---------- intro
    if big_intro > 0:
        k = ease(t / 0.8)
        fr.alpha_composite(with_alpha(Image.new("RGBA", (W, H), NAVY + (110,)), big_intro))
        fw = wave(FLAG_BIG, t, 18, speed=5)
        sc = 0.85 + 0.15 * k
        fw2 = fw.resize((int(fw.width * sc), int(fw.height * sc)), Image.LANCZOS)
        fr.alpha_composite(with_alpha(fw2, big_intro * k), ((W - fw2.width) // 2, 330 - fw2.height // 2 + 40))
        tx = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
        td = ImageDraw.Draw(tx)
        k2 = ease((t - 0.35) / 0.7)
        text_c(td, (W // 2, 70), "ҚАЗАҚСТАН РЕСПУБЛИКАСЫ", font(50, "Bold"), WHITE, 3, NAVY)
        n = int(round(35 * ease((t - 0.5) / 1.6)))
        text_c(td, (W // 2, 235), f"{n}", font(250, "Black"), GOLD, 6, NAVY)
        text_c(td, (W // 2, 390), "ЖЫЛДЫҚ ТӘУЕЛСІЗДІК", font(56, "Black"), WHITE, 4, NAVY)
        text_c(td, (W // 2, 470), "16 желтоқсан 1991 — 2026", font(38, "SemiBold", False), (210, 240, 250), 3, NAVY)
        fr.alpha_composite(with_alpha(tx, big_intro * k2), (0, 600 + int((1 - k2) * 60)))

    # ---------- infographic cards
    for im, a, b in CARDS:
        v = env(t, a, b, 0.55, 0.35)
        if v > 0:
            x = (W - im.width) // 2 - int((1 - ease((t - a) / 0.55)) * 300)
            fr.alpha_composite(with_alpha(im, v), (x, 1060 if im.height < 560 else 1020))

    # ---------- final greeting
    if big_final > 0:
        k = ease((t - 12.3) / 0.8)
        fr.alpha_composite(with_alpha(Image.new("RGBA", (W, H), NAVY + (90,)), big_final))
        fw = wave(FLAG_BIG, t, 18, speed=5)
        fr.alpha_composite(with_alpha(fw, big_final), ((W - fw.width) // 2, 230 + int((1 - k) * -80)))
        tx = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
        td = ImageDraw.Draw(tx)
        k2 = ease((t - 12.6) / 0.7)
        text_c(td, (W // 2, 60), "16 ЖЕЛТОҚСАН", font(92, "Black"), GOLD, 5, NAVY)
        text_c(td, (W // 2, 175), "ТӘУЕЛСІЗДІК КҮНІ", font(74, "Black"), WHITE, 5, NAVY)
        text_c(td, (W // 2, 275), "ҚҰТТЫ БОЛСЫН!", font(80, "Black"), WHITE, 5, NAVY)
        text_c(td, (W // 2, 380), "Мәңгілік ел — мәңгі жасасын!", font(42, "SemiBold", False), (210, 240, 250), 3,
               NAVY)
        fr.alpha_composite(with_alpha(tx, big_final * k2), (0, 760 + int((1 - k2) * 60)))
        sd = ImageDraw.Draw(fr)
        for (x0, y0, r, sp, ph) in SPARK:
            y = (y0 + (t - 12.3) * sp) % H
            x = x0 + 20 * math.sin(t * 2 + ph)
            al = int(220 * big_final * (0.5 + 0.5 * math.sin(t * 6 + ph)))
            sd.ellipse([x - r, y - r, x + r, y + r], fill=GOLD + (al,))

    # ---------- bottom: subtitles + ornament
    fr.alpha_composite(BOTGRAD, (0, H - 520))
    fr.alpha_composite(ORN, (0, H - 60))
    for a, b, im in SUBIMG:
        v = env(t, a, b, 0.25, 0.2)
        if v > 0:
            yo = int((1 - ease((t - a) / 0.25)) * 20)
            fr.alpha_composite(with_alpha(im, v), ((W - im.width) // 2, H - 110 - im.height + yo))
    return fr


if PREVIEW:
    for t in [1.8, 4.5, 7.5, 10.5, 14.0]:
        frame(t).save(f"{OUT}_{t}.png")
    sys.exit()

ff = subprocess.Popen([
    "ffmpeg", "-v", "error", "-y", "-i", SRC,
    "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-filter_complex",
    "[0:v]fps=30,scale=1080:1920,eq=saturation=1.12:contrast=1.04,format=yuv420p[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
    "-map", "[v]", "-map", "0:a:0", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
for i in range(N):
    ff.stdin.write(frame(i / FPS).tobytes())
    if i % 60 == 0:
        print(i, N, flush=True)
ff.stdin.close()
ff.wait()
print("done", ff.returncode)
