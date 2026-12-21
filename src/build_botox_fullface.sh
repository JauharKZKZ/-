#!/usr/bin/env bash
# Builds output/jauhar_botox_fullface_kk.mp4
# usage: src/build_botox_fullface.sh <input.mov> <face_landmarker.task> <workdir>
set -euo pipefail
IN=$1; MODEL=$2; W=$3
cd "$(dirname "$0")/.."
python3 src/track_face.py "$IN" "$MODEL" 28.5 43.6 "$W/face.json"
python3 src/make_ass.py output/jauhar_botox_fullface_kk.ass soft
rm -rf "$W/ov2"
node src/render_overlay2.js src/overlay_botox_fullface.html "$W/ov2" 46.37 30 "" "$W/face.json"
python3 src/make_sfx.py "$W/ov2/sounds.json" 46.37 "$W/sfx.wav"
# frosted glass = blurred video shown through the panel mask, then UI, then subtitles; voice + soft SFX
ffmpeg -v error -y -i "$IN" -framerate 30 -i "$W/ov2/mask/f%05d.png" -framerate 30 -i "$W/ov2/ui/f%05d.png" -i "$W/sfx.wav" \
  -filter_complex "[0:v]fps=30,scale=1080:1920,setsar=1,split[a][b];[b]gblur=sigma=22,eq=brightness=0.03,format=rgb24[bl];\
[1:v]alphaextract[m];[bl][m]alphamerge[g];[a][g]overlay=0:0:eof_action=pass[c];[c][2:v]overlay=0:0:eof_action=pass,\
ass=output/jauhar_botox_fullface_kk.ass:fontsdir=/usr/share/fonts/opentype/inter,format=yuv420p[v];\
[0:a:0]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[voice];[3:a]volume=1.6[fx];[voice][fx]amix=inputs=2:duration=first:normalize=0[aout]" \
  -map "[v]" -map "[aout]" -c:v libx264 -preset medium -crf 20 -profile:v high -c:a aac -b:a 192k -movflags +faststart \
  output/jauhar_botox_fullface_kk.mp4
