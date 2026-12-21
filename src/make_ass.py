"""Builds Kazakh karaoke subtitles (same style as jauhar_procedures_kk.ass).
Each line: list of (word, start, end) in seconds (word timings from Whisper, text corrected by hand).
"""
import sys

LINES = [
    [("Пациентіміз", .53, 1.67), ("«Королевский", 1.67, 2.33), ("коктейль»", 2.33, 2.77)],
    [("процедурасының", 2.77, 3.57), ("екінші", 3.57, 4.27), ("курсын", 4.27, 5.13), ("алды,", 5.13, 5.55)],
    [("және", 5.59, 5.99), ("ботокс", 5.99, 6.69), ("фулфейс", 6.69, 7.17), ("процедурасына", 7.17, 7.99)],
    [("бүгін", 7.99, 8.33), ("коррекция", 8.33, 8.81), ("жасадық.", 8.81, 9.25)],
    [("Бетіңізде", 9.99, 10.45), ("қандай", 10.47, 10.85), ("өзгеріс", 10.85, 11.27), ("болды,", 11.27, 11.53)],
    [("бір", 11.53, 11.69), ("салғанда?", 11.69, 12.15)],
    [("Бетімдегі", 12.51, 13.43), ("дақтарым", 13.43, 14.71), ("кетті,", 14.71, 15.35)],
    [("морщиналар", 15.43, 16.51), ("кетті,", 16.51, 17.33)],
    [("шеке", 17.33, 18.39), ("жылтырады,", 18.39, 19.21)],
    [("қасым", 19.23, 19.69), ("көтерілді,", 19.69, 20.51)],
    [("қабағым", 20.51, 22.29), ("көтерілді.", 22.29, 22.67)],
    [("Өте", 23.21, 24.13), ("әдемі", 24.13, 24.39), ("болды.", 24.39, 24.73)],
    [("Өте", 26.91, 27.75), ("әдемі", 27.75, 28.11), ("болды", 28.11, 28.37), ("бетіңіз.", 28.37, 29.03)],
    [("Қабақты", 29.03, 30.03), ("түйеміз,", 30.03, 30.67)],
    [("қабақты", 30.77, 31.85), ("көтереміз,", 31.85, 32.71)],
    [("өте", 32.77, 33.47), ("жақсы,", 33.47, 33.85)],
    [("мұрынды", 33.85, 34.97), ("да", 34.97, 35.61), ("жиырамыз.", 35.61, 36.21)],
    [("Бүгін", 36.21, 37.23), ("осы", 37.23, 37.47), ("жермен", 37.47, 37.75), ("жұмыс", 37.75, 38.03), ("жасадық,", 38.03, 38.41)],
    [("және", 38.41, 38.57), ("көз", 38.57, 38.95), ("айналасымен", 38.95, 39.57)],
    [("жұмыс", 42.10, 42.81), ("жасадық.", 42.81, 43.37)],
    [("Өте", 43.37, 43.75), ("керемет", 43.75, 44.35), ("нәтиже.", 44.35, 44.99)],
]

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: K,Inter ExtraBold,68,&H000AD6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,5,3,2,90,90,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


out = [HEAD]
for i, ln in enumerate(LINES):
    start = max(0, ln[0][1] - 0.1)
    end = ln[-1][2] + 0.1
    if i + 1 < len(LINES):
        end = min(end + 0.3, LINES[i + 1][0][1] - 0.12)
    parts, cur = [], start
    for w, s, e in ln:
        nxt = e
        parts.append(f"{{\\kf{max(1, round((nxt - cur) * 100))}}}{w}")
        cur = nxt
    out.append(f"Dialogue: 0,{ts(start)},{ts(end)},K,,0,0,0,,{{\\fad(120,120)}}" + " ".join(parts) + "\n")

txt = "".join(out)
if len(sys.argv) > 2 and sys.argv[2] == "soft":
    # small, calm subtitle at the very bottom: white text, blush-rose karaoke fill, thin cocoa outline
    txt = txt.replace("Style: K,Inter ExtraBold,68,&H000AD6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,5,3,2,90,90,330,1",
                      "Style: K,Inter SemiBold,46,&H00C8B6F6,&H00FFFFFF,&H40363038,&H8C000000,-1,0,0,0,100,100,0.5,0,1,2.6,1.5,2,110,110,120,1")
open(sys.argv[1], "w", encoding="utf-8").write(txt)
