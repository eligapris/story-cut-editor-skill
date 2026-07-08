#!/usr/bin/env python3
"""
Produce ONE finished clip: cut from source, reframed for mobile (or left in source
aspect), captions burned in from the master transcript (never re-transcribed).

Usage:
    python3 cut_and_caption_clip.py SOURCE.mp4 MASTER_TRANSCRIPT.json OUTPUT.mp4 \
        --start 656 --end 706 \
        --aspect 9:16 --caption-style karaoke

    # No reframe, no captions:
    python3 cut_and_caption_clip.py SOURCE.mp4 MASTER_TRANSCRIPT.json OUTPUT.mp4 \
        --start 0 --end 30 --aspect source --caption-style none
"""
import argparse
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    print(f"$ {' '.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("master_transcript")
    ap.add_argument("output")
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--aspect", default="source", help="9:16, 1:1, 4:5, or 'source'")
    ap.add_argument("--caption-style", choices=["karaoke", "clean", "none"], default="karaoke")
    ap.add_argument("--words-per-card", type=int, default=4)
    ap.add_argument("--font", default="Arial Black")
    ap.add_argument("--fontsize", type=int, default=22)
    ap.add_argument("--keep-temp", action="store_true")
    args = ap.parse_args()

    duration = args.end - args.start
    workdir = f"/tmp/story_clip_{abs(hash((args.output, args.start)))}"
    os.makedirs(workdir, exist_ok=True)
    raw_cut = f"{workdir}/raw_cut.mp4"
    sliced_json = f"{workdir}/words.json"
    ass_path = f"{workdir}/captions.ass"

    run(["ffmpeg", "-y", "-i", args.source, "-ss", str(args.start), "-t", str(duration),
         "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", raw_cut])

    vf_parts = []
    out_w = out_h = None
    if args.aspect != "source":
        crop_result = subprocess.run(
            ["python3", f"{SCRIPT_DIR}/smart_crop.py", raw_cut,
             "--start", "0", "--duration", str(duration), "--target-aspect", args.aspect],
            capture_output=True, text=True)
        print(crop_result.stderr, file=sys.stderr)
        crop_info = json.loads(crop_result.stdout.strip())
        vf_parts.append(crop_info["filter"])
        out_w = 1080
        aw, ah = (int(x) for x in args.aspect.split(":"))
        out_h = int(out_w * ah / aw)
    else:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0", raw_cut],
            capture_output=True, text=True).stdout.strip()
        out_w, out_h = (int(v) for v in probe.split(","))

    if args.caption_style != "none":
        run(["python3", f"{SCRIPT_DIR}/slice_transcript.py", args.master_transcript,
             str(args.start), str(args.end), sliced_json])
        run(["python3", f"{SCRIPT_DIR}/make_captions_ass.py", sliced_json, ass_path,
             "--style", args.caption_style, "--words-per-card", str(args.words_per_card),
             "--font", args.font, "--fontsize", str(args.fontsize),
             "--video-width", str(out_w), "--video-height", str(out_h)])
        vf_parts.append(f"ass={ass_path}")

    cmd = ["ffmpeg", "-y", "-i", raw_cut]
    if vf_parts:
        cmd += ["-vf", ",".join(vf_parts)]
    cmd += ["-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", args.output]
    run(cmd)

    if not args.keep_temp:
        subprocess.run(["rm", "-rf", workdir])

    print(f"\n✅ Clip done -> {args.output} ({out_w}x{out_h})")


if __name__ == "__main__":
    main()
