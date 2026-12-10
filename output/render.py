import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, OUT, SRT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS, DUR = 1080, 1920, 30, 17.59
N = int(DUR * FPS)
FD = "/tmp/claude-0/s/895788759372/scratchpad/fonts/"
CREAM = (238, 224, 196)
GOLD = (214, 178, 112)

def font(name, size, wght=None):
    f = ImageFont.truetype(FD + name, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f

F_TITLE = font("PlayfairDisplay-Italic_wght.ttf", 118, 500)
F_SUB = font("CormorantGaramond-Italic_wght.ttf", 66, 600)
F_CAPS = font("Montserrat_wght.ttf", 26, 500)
F_CAPS_S = font("Montserrat_wght.ttf", 21, 500)
F_NUM = font("PlayfairDisplay_wght.ttf", 64, 500)
F_CLOCK = font("PlayfairDisplay_wght.ttf", 50, 500)
F_TICK = font("Montserrat_wght.ttf", 19, 500)

def subs_from_srt(path):
    out = []
    def ts(s):
        h, m, r = s.split(":"); sec, ms = r.split(",")
        return int(h)*3600 + int(m)*60 + int(sec) + int(ms)/1000
    for block in open(path, encoding="utf-8").read().strip().split("\n\n"):
        lines = block.strip().split("\n")
        a, b = lines[1].split(" --> ")
        out.append((ts(a), ts(b), "\n".join(lines[2:])))
    return out
SUBS = subs_from_srt(SRT)

def ease(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def fade(t, a, b, d=0.5): return ease((t-a)/d) * ease((b-t)/d)

def spaced(draw, xy, text, f, fill, sp=6, anchor="l"):
    w = sum(draw.textlength(c, font=f) for c in text) + sp*(len(text)-1)
    x, y = xy
    if anchor == "m": x -= w/2
    if anchor == "r": x -= w
    for c in text:
        draw.text((x, y), c, font=f, fill=fill)
        x += draw.textlength(c, font=f) + sp
    return w

def shadowed(base, painter, blur=10, strength=200):
    sh = Image.new("RGBA", base.size, (0,0,0,0))
    painter(ImageDraw.Draw(sh), (0,0,0,strength))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(sh)
    painter(ImageDraw.Draw(base), None)

def A(c, a): return c + (int(255*a),)

def speed_at(t):
    # decorative smooth speed curve, km/h
    return 44 + 9*math.sin(t*0.45) + 4*math.sin(t*1.3+1) + 2*math.sin(t*2.7)

def frame(i):
    t = i / FPS
    im = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(im)

    # corner brackets (viewfinder frame)
    m, L = 46, 70
    for (x, y, sx, sy) in [(m,m,1,1),(W-m,m,-1,1),(m,H-m,1,-1),(W-m,H-m,-1,-1)]:
        d.line([(x, y+sy*L), (x, y), (x+sx*L, y)], fill=A(CREAM, .55), width=2)

    # ---- intro title ----
    a = fade(t, 0.2, 3.6, 0.7)
    if a > 0:
        lift = (1-ease((t-0.2)/1.2))*30
        def p(dr, sh):
            c = sh or A(CREAM, a)
            g = sh or A(GOLD, a)
            spaced(dr, (W/2, 760+lift), "ТҮНГІ САПАР  ·  NIGHT DRIVE", F_CAPS, g, sp=7, anchor="m")
            dr.text((W/2, 880+lift), "Түнгі Шымкент", font=F_TITLE, fill=c, anchor="mm")
            lw = 260*ease((t-0.6)/1.0)
            dr.line([(W/2-lw, 975+lift), (W/2+lw, 975+lift)], fill=g, width=2)
            dr.ellipse([W/2-5, 970+lift, W/2+5, 980+lift], fill=g)
            spaced(dr, (W/2, 1005+lift), "11 · XII · 2026", F_CAPS, c, sp=9, anchor="m")
        shadowed(im, p, blur=14, strength=int(170*a))

    # ---- HUD (after intro) ----
    h = ease((t-2.8)/0.8) * ease((DUR-t)/0.6)
    if h > 0:
        def hud(dr, sh):
            c = sh or A(CREAM, h); g = sh or A(GOLD, h); c2 = sh or A(CREAM, .7*h)
            # top-left: location
            spaced(dr, (92, 108), "ШЫМКЕНТ", F_CAPS, c, sp=8)
            dr.line([(92, 150), (300, 150)], fill=g, width=2)
            spaced(dr, (92, 166), "42°21′29″ N", F_CAPS_S, c2, sp=3)
            spaced(dr, (92, 198), "69°38′02″ E", F_CAPS_S, c2, sp=3)
            # top-right: clock
            s = 2*60+58 + int(t)
            clock = f"00:{s//60:02d}"
            dr.text((W-92, 100), clock, font=F_CLOCK, fill=c, anchor="ra")
            secs = f":{s%60:02d}"
            spaced(dr, (W-92, 166), "ЖЕРГІЛІКТІ УАҚЫТ", F_CAPS_S, g, sp=3, anchor="r")
            # REC dot
            if int(t*2) % 2 == 0:
                dr.ellipse([W-92-300, 122, W-92-286, 136], fill=sh or (200, 60, 50, int(230*h)))
        shadowed(im, hud, blur=8, strength=int(160*h))

        # speedometer bottom-right
        cx, cy, R = W-210, H-250, 135
        v = speed_at(t)
        def gauge(dr, sh):
            c = sh or A(CREAM, h); g = sh or A(GOLD, h); c2 = sh or A(CREAM, .6*h)
            a0, a1 = 135, 405  # degrees, 0..120 km/h
            dr.arc([cx-R, cy-R, cx+R, cy+R], a0, a1, fill=c2, width=2)
            dr.arc([cx-R+10, cy-R+10, cx+R-10, cy+R-10], a0, a0+(a1-a0)*v/120, fill=g, width=5)
            for k in range(0, 121, 10):
                ang = math.radians(a0 + (a1-a0)*k/120)
                r1 = R-22 if k % 20 == 0 else R-15
                dr.line([(cx+math.cos(ang)*r1, cy+math.sin(ang)*r1), (cx+math.cos(ang)*(R-4), cy+math.sin(ang)*(R-4))],
                        fill=c, width=3 if k % 20 == 0 else 1)
                if k % 40 == 0:
                    dr.text((cx+math.cos(ang)*(R-44), cy+math.sin(ang)*(R-44)), str(k), font=F_TICK, fill=c2, anchor="mm")
            ang = math.radians(a0 + (a1-a0)*v/120)
            dr.line([(cx-math.cos(ang)*14, cy-math.sin(ang)*14), (cx+math.cos(ang)*(R-30), cy+math.sin(ang)*(R-30))], fill=c, width=4)
            dr.ellipse([cx-9, cy-9, cx+9, cy+9], fill=g)
            dr.text((cx, cy+62), f"{v:.0f}", font=F_NUM, fill=c, anchor="mm")
            spaced(dr, (cx, cy+104), "КМ/САҒ", F_CAPS_S, g, sp=5, anchor="m")
        shadowed(im, gauge, blur=8, strength=int(170*h))

        # bottom-left: timeline / film strip
        def tl(dr, sh):
            c = sh or A(CREAM, h); g = sh or A(GOLD, h); c2 = sh or A(CREAM, .45*h)
            x0, x1, y = 92, 640, H-150
            spaced(dr, (x0, y-66), "ЖОЛ  ·  ROUTE  01", F_CAPS_S, g, sp=5)
            dr.line([(x0, y), (x1, y)], fill=c2, width=2)
            px = x0 + (x1-x0)*t/DUR
            dr.line([(x0, y), (px, y)], fill=c, width=3)
            for k in range(6):
                xx = x0 + (x1-x0)*k/5
                dr.line([(xx, y-8), (xx, y+8)], fill=c2, width=2)
            dr.ellipse([px-8, y-8, px+8, y+8], fill=g)
            spaced(dr, (x0, y+24), f"00:{int(t):02d}  /  00:{int(DUR):02d}", F_CAPS_S, c2, sp=3)
        shadowed(im, tl, blur=8, strength=int(160*h))

    # ---- subtitles ----
    for (a0, a1, text) in SUBS:
        sa = fade(t, a0, a1, 0.35)
        if sa > 0:
            lines = text.split("\n")
            def sp_(dr, sh):
                y = 1430 - (len(lines)-1)*40
                for ln in lines:
                    dr.text((W/2, y), ln, font=F_SUB, fill=sh or A(CREAM, sa), anchor="mm")
                    y += 80
                if not sh:
                    dr.line([(W/2-40, y-20), (W/2+40, y-20)], fill=A(GOLD, sa), width=2)
            shadowed(im, sp_, blur=12, strength=int(235*sa))
    return im

vf = (f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
      "eq=contrast=1.06:saturation=0.82:gamma=1.04,"
      "colorbalance=rs=.05:gs=.01:bs=-.06:rm=.04:bm=-.04:rh=.03:bh=-.05,"
      "noise=alls=7:allf=t,vignette=PI/4.5[bg];"
      "[bg][1:v]overlay=format=auto,format=yuv420p[v]")
cmd = ["ffmpeg", "-v", "error", "-y", "-i", SRC,
       "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-filter_complex", vf, "-map", "[v]", "-map", "0:a:0",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
       "-t", str(DUR), "-movflags", "+faststart", OUT]
if len(sys.argv) > 4:  # preview stills
    for tt in map(float, sys.argv[4].split(",")):
        frame(int(tt*FPS)).save(f"{OUT}_{tt}.png")
    sys.exit()
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait()
print("done", p.returncode)
