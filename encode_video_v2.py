#!/usr/bin/env python3
"""Encode the ArgueJury v2 demo video: PIL slow-zoom per scene (1.00 -> 1.08)
piped as raw video to ffmpeg libx264. Same proven recipe as the v1 ArgueJury video
and the ArgueJury video (pure ffmpeg zoompan was too slow on this VM).

7 scenes x 159 frames @ 30fps = 1113 frames = 37.1s, 1280x720, H.264.
"""
import subprocess
from PIL import Image

FRAMES = "/home/hatch/workspace/genlayer/milestone-arguejury-w1/video-frames-v2"
OUT = "/home/hatch/workspace/genlayer/milestone-arguejury-w1/argue-jury-v2-demo.mp4"
W, H = 1280, 720
FPS = 30
PER_SCENE = 159  # 5.3s per scene; 7 x 159 = 1113 frames = 37.1s

cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
       "-crf", "20", "-preset", "medium", "-movflags", "+faststart", OUT]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

n = 0
for scene in range(1, 8):
    base = Image.open(f"{FRAMES}/s{scene}.png").convert("RGB")
    for i in range(PER_SCENE):
        scale = 1.00 + 0.08 * (i / (PER_SCENE - 1))
        zw, zh = int(W * scale), int(H * scale)
        zoomed = base.resize((zw, zh), Image.LANCZOS)
        left, top = (zw - W) // 2, (zh - H) // 2
        proc.stdin.write(zoomed.crop((left, top, left + W, top + H)).tobytes())
        n += 1
    print(f"scene {scene} done ({n} frames)")

proc.stdin.close()
proc.wait()
print("ffmpeg exit:", proc.returncode, "| frames:", n, "| out:", OUT)
