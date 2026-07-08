#!/usr/bin/env python3
"""
Decide how to reframe a landscape clip for vertical/square mobile delivery, and
print the ffmpeg filter string to do it.

Two strategies:
  face-crop   - if a face is reliably detected, crop tight around it (used in the
                original social-clip-captioner skill). Best when the presenter's
                face is on screen for the whole clip.
  blur-pad    - if no face is detected (e.g. the source goes full-screen on a
                browser/app demo with no webcam bubble), don't force a crop that
                cuts off the actual content. Instead scale the full frame to fit
                the target width and fill the remaining vertical space with a
                blurred, darkened copy of the same frame. This was the fix used
                after face-crop produced a broken clip that zoomed into unrelated
                background text instead of the subject.

This script auto-picks the strategy per clip (checks for a face first) and always
tells you which one it used — verify visually when it falls back to blur-pad, since
that's the "this segment doesn't have a clean face crop option" signal.

Usage:
    python3 smart_crop.py INPUT.mp4 --start 0 --duration 30 --target-aspect 9:16
    -> prints a JSON object: {"strategy": "face-crop"|"blur-pad", "filter": "<ffmpeg -vf filter string>"}
"""
import argparse
import json
import subprocess
import sys
import tempfile

import cv2


def get_video_size(path):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=width,height", "-of", "csv=p=0", path]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
    w, h = out.split(",")
    return int(w), int(h)


def sample_frames(path, start, duration, n=8):
    frames = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            t = start + duration * (i + 0.5) / n
            out = f"{td}/f_{i}.jpg"
            subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", path, "-vframes", "1", out],
                            capture_output=True)
            img = cv2.imread(out)
            if img is not None:
                frames.append(img)
    return frames


def detect_face_centers(frames):
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    centers = []
    for img in frames:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
        if len(faces) == 0:
            continue
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        centers.append(x + w / 2)
    return centers, len(frames)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_video")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--duration", type=float, default=10.0)
    ap.add_argument("--target-aspect", default="9:16")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--min-face-hit-rate", type=float, default=0.3,
                     help="Fraction of sampled frames that must show a face to trust face-crop over blur-pad.")
    args = ap.parse_args()

    src_w, src_h = get_video_size(args.input_video)
    aw, ah = (int(x) for x in args.target_aspect.split(":"))
    out_w = 1080
    out_h = int(out_w * ah / aw)

    frames = sample_frames(args.input_video, args.start, args.duration, args.samples)
    centers, n_frames = detect_face_centers(frames)
    hit_rate = len(centers) / max(1, n_frames)

    if hit_rate >= args.min_face_hit_rate:
        target_w_src = int(src_h * aw / ah)
        target_w_src = min(target_w_src, src_w)
        avg_center = sum(centers) / len(centers)
        x = int(avg_center - target_w_src / 2)
        x = max(0, min(x, src_w - target_w_src))
        vf = f"crop={target_w_src}:{src_h}:{x}:0,scale={out_w}:{out_h}:flags=lanczos,setsar=1"
        result = {"strategy": "face-crop", "filter": vf,
                  "note": f"{len(centers)}/{n_frames} frames had a detected face"}
    else:
        vf = (
            f"split=2[bg][fg];"
            f"[bg]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,"
            f"crop={out_w}:{out_h},gblur=sigma=25,eq=brightness=-0.05[bgblur];"
            f"[fg]scale={out_w}:-2[fgscaled];"
            f"[bgblur][fgscaled]overlay=(W-w)/2:(H-h)/2,setsar=1"
        )
        result = {"strategy": "blur-pad", "filter": vf,
                  "note": f"only {len(centers)}/{n_frames} frames had a face (below {args.min_face_hit_rate:.0%} threshold) — verify output manually"}

    print(json.dumps(result))
    print(f"[smart_crop] {result['strategy']}: {result['note']}", file=sys.stderr)


if __name__ == "__main__":
    main()
