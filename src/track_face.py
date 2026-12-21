"""Tracks face landmarks (MediaPipe Face Landmarker) on the 1080x1920@30fps video
for a time range and writes smoothed 2D points for the botox zones.
usage: python3 track_face.py input.mov face_landmarker.task t0 t1 out.json
"""
import json, subprocess, sys
import numpy as np
import mediapipe as mp

src, model, t0, t1, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
W, H, FPS = 1080, 1920, 30
IDX = [10, 151, 9, 8, 168, 6, 55, 285, 105, 334, 107, 336, 66, 296, 69, 299, 67, 297, 109, 338, 33, 263,
       130, 359, 226, 446, 230, 450, 193, 417, 196, 419, 61, 291, 0, 17, 37, 267, 84, 314, 205, 425, 50, 280,
       234, 454, 127, 356, 152, 175, 199, 200, 1, 4, 98, 327]

opts = mp.tasks.vision.FaceLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=model),
    running_mode=mp.tasks.vision.RunningMode.VIDEO, num_faces=1)
lm = mp.tasks.vision.FaceLandmarker.create_from_options(opts)

proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps={FPS},scale={W}:{H}',
                         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
f0, f1 = int(round(t0 * FPS)), int(round(t1 * FPS))
frames, i = {}, 0
while True:
    buf = proc.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    if f0 <= i <= f1:
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.frombuffer(buf, np.uint8).reshape(H, W, 3))
        r = lm.detect_for_video(img, int(i * 1000 / FPS))
        if r.face_landmarks:
            p = r.face_landmarks[0]
            frames[i] = [[p[k].x * W, p[k].y * H] for k in IDX]
    i += 1
proc.wait()

# fill gaps + temporal smoothing (centered moving average, 5 frames)
keys = list(range(f0, f1 + 1))
arr = np.full((len(keys), len(IDX), 2), np.nan)
for j, k in enumerate(keys):
    if k in frames: arr[j] = frames[k]
for c in range(len(IDX)):
    for d in range(2):
        v = arr[:, c, d]; ok = ~np.isnan(v)
        arr[:, c, d] = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
ker = np.ones(5) / 5
sm = np.empty_like(arr)
for c in range(len(IDX)):
    for d in range(2):
        v = np.pad(arr[:, c, d], 2, mode='edge'); sm[:, c, d] = np.convolve(v, ker, 'valid')
print('detected', len(frames), 'of', len(keys), 'frames')
json.dump({'fps': FPS, 'f0': f0, 'idx': IDX, 'pts': np.round(sm, 1).tolist()}, open(out, 'w'))
