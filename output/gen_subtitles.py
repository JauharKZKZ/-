# Generates subs.ass: delicate subtitles + small corner infographic
def t(s):
    h=int(s//3600); m=int(s%3600//60); sec=s%60
    return f"{h}:{m:02d}:{sec:05.2f}"

# colours (&HAABBGGRR)
GOLD="&H7EA2C9&"; DARK="&H2A2E3A&"; ROSE="&H9C8FD8&"; MUTED="&H6E7480&"

subs=[ # start,end,[(word,dur)] karaoke lines
 (0.00,1.40,"Қайырлы күн, баршаңызға!"),
 (1.40,2.60,"Халдарыңыз қалай?"),
 (2.60,4.90,"Қазір кабинетімді дайындап,"),
 (4.90,6.34,"барлығын стерильді,"),
 (6.34,8.10,"одноразовый түрде дайындап қойдым."),
 (8.22,10.48,"Бүгінгі болатын процедура —"),
 (10.48,11.60,"ботокс волос"),
 (11.60,14.60,"және королевский коктейль процедурасы."),
 (15.36,17.60,"Күндеріңізге сәттілік!"),
 (17.76,20.90,"Пациентім алыстан келеді —\\NҚызылордадан."),
 (21.60,25.30,"Қазір дайындықпен күтіп тұрмын."),
 (26.28,29.40,"Керемет көңіл күймен!"),
]

def rrect(x,y,w,h,r):
    # rounded rect drawing path with bezier corners
    k=r*0.45
    return (f"m {x+r} {y} l {x+w-r} {y} b {x+w-k} {y} {x+w} {y+k} {x+w} {y+r} "
            f"l {x+w} {y+h-r} b {x+w} {y+h-k} {x+w-k} {y+h} {x+w-r} {y+h} "
            f"l {x+r} {y+h} b {x+k} {y+h} {x} {y+h-k} {x} {y+h-r} "
            f"l {x} {y+r} b {x} {y+k} {x+k} {y} {x+r} {y}")

def circle(cx,cy,r):
    k=r*0.552
    return (f"m {cx} {cy-r} b {cx+k} {cy-r} {cx+r} {cy-k} {cx+r} {cy} "
            f"b {cx+r} {cy+k} {cx+k} {cy+r} {cx} {cy+r} b {cx-k} {cy+r} {cx-r} {cy+k} {cx-r} {cy} "
            f"b {cx-r} {cy-k} {cx-k} {cy-r} {cx} {cy-r}")

END=29.40
ev=[]
def D(layer,st,en,style,text): ev.append(f"Dialogue: {layer},{t(st)},{t(en)},{style},,0,0,0,,{text}")

# ---- subtitles (bottom, soft glow, gentle rise+fade) ----
for st,en,txt in subs:
    D(5,st,en,"Sub",f"{{\\fad(220,220)\\move(540,1618,540,1606,0,260)}}{txt}")

# ---- infographic card (top-right, small) ----
X,Y,W=742,150,300
rows=[ # (appear time, kind, text)
 (5.70,"check","Кабинет стерильді"),
 (6.40,"check","Бір реттік құралдар"),
 (8.30,"label","ПРОЦЕДУРАЛАР"),
 (10.50,"dot","Ботокс"),
 (12.00,"dot","Королевский коктейль"),
 (19.80,"pin","Пациент: Қызылорда"),
 (21.70,"live","Дайындық · күтудемін"),
]
H=78+len(rows)*44+14
c0=0.6
# shadow + card + accent line
D(0,c0,END,"Draw",f"{{\\pos(0,6)\\fad(500,300)\\1c&H000000&\\1a&HD8&\\blur10\\p1}}{rrect(X,Y,W,H,22)}")
D(1,c0,END,"Draw",f"{{\\pos(0,0)\\fad(500,300)\\1c&HFAFBFD&\\1a&H28&\\bord1\\3c{GOLD}\\3a&H90&\\p1}}{rrect(X,Y,W,H,22)}")
D(2,c0,END,"Draw",f"{{\\pos(0,0)\\fad(500,300)\\1c{GOLD}\\1a&H30&\\p1}}m {X+24} {Y+62} l {X+W-24} {Y+62} l {X+W-24} {Y+63.5} l {X+24} {Y+63.5}")
D(3,c0,END,"CardHead",f"{{\\an4\\pos({X+24},{Y+36})\\fad(600,300)}}БҮГІНГІ КҮН")
for i,(st,kind,txt) in enumerate(rows):
    cy=Y+78+i*44+16
    tx=X+56; fx=f"\\fad(350,300)"
    mv=f"\\move({tx+14},{cy},{tx},{cy},0,350)"
    if kind=="check":
        D(3,st,END,"Draw",f"{{\\pos(0,0){fx}\\1c{GOLD}\\1a&H20&\\p1}}{circle(X+34,cy,9)}")
        D(4,st,END,"Draw",f"{{\\pos(0,0){fx}\\1a&HFF&\\bord1.6\\3c&HFFFFFF&\\p1}}m {X+29.5} {cy+0.5} l {X+33} {cy+4} l {X+39} {cy-3.5}")
        D(4,st,END,"Item",f"{{\\an4{mv}{fx}}}{txt}")
    elif kind=="label":
        D(4,st,END,"Label",f"{{\\an4\\move({X+38},{cy+2},{X+24},{cy+2},0,350){fx}}}{txt}")
    elif kind=="dot":
        D(3,st,END,"Draw",f"{{\\pos(0,0){fx}\\1c{ROSE}\\p1}}{circle(X+34,cy,4.5)}")
        D(4,st,END,"Item",f"{{\\an4{mv}{fx}}}{txt}")
    elif kind=="pin":
        D(3,st,END,"Draw",f"{{\\pos(0,0){fx}\\1a&HFF&\\bord1.6\\3c{GOLD}\\p1}}{circle(X+34,cy,8)}")
        D(3,st,END,"Draw",f"{{\\pos(0,0){fx}\\1c{GOLD}\\p1}}{circle(X+34,cy,3)}")
        D(4,st,END,"Item",f"{{\\an4{mv}{fx}}}{txt}")
    elif kind=="live":
        # pulsing dot
        p=st
        while p<END:
            e=min(p+1.2,END)
            D(3,p,e,"Draw",f"{{\\pos(0,0)\\1c&H7FC98A&\\1a&H60&\\t(0,1200,\\1a&HFF&\\fscx100)\\p1}}{circle(X+34,cy,10)}")
            p=e
        D(4,st,END,"Draw",f"{{\\pos(0,0){fx}\\1c&H6FB97A&\\p1}}{circle(X+34,cy,4.5)}")
        D(4,st,END,"Item",f"{{\\an4{mv}{fx}\\c{MUTED}\\i1}}{txt}")

hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter Light,58,&H00FFFFFF,&H00FFFFFF,&H7A1E1A1A,&HB4000000,0,0,0,0,100,100,1.2,0,1,2.6,0,5,80,80,0,1
Style: Draw,Inter,20,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: CardHead,Inter Medium,21,{DARK.replace('&H','&H00')},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,4,0,1,0,0,4,0,0,0,1
Style: Label,Inter Medium,17,{GOLD.replace('&H','&H00')},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,3.5,0,1,0,0,4,0,0,0,1
Style: Item,Inter,23,{DARK.replace('&H','&H00')},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0.3,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# soft glow on subtitles: blur the outline
ev=[e.replace("{\\fad(220,220)","{\\blur3.5\\fad(220,220)") for e in ev]
open("subs.ass","w").write(hdr+"\n".join(ev)+"\n")
print(len(ev),"events")
