#!/usr/bin/env python3
"""
Top-level orchestrator: given a source (URL or local file) and a list of
{start, end, label} segments already chosen (see SKILL.md for how those get chosen),
produce the finished, captioned, mobile-cropped, joined story video.

This script does NOT decide which moments matter — that judgment step happens before
this runs (a human picks them, or Claude reads the full transcript and picks them; see
SKILL.md "Step 2"). This script only handles the mechanical part once the segment list
exists.

Usage:
    python3 build_story.py SOURCE OUTPUT.mp4 --segments segments.json \
        [--aspect 9:16] [--caption-style karaoke] [--transition cut|crossfade] [--model medium]

segments.json format:
    [
      {"start": 656, "end": 706, "label": "stat_reveal"},
      {"start": 396, "end": 460, "label": "user_story"},
      ...
    ]
Segments are cut and joined in the order given — order them for narrative flow, not
necessarily chronological source order.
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
    ap.add_argument("source", help="URL or local file path")
    ap.add_argument("output")
    ap.add_argument("--segments", required=True, help="Path to segments.json")
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--caption-style", choices=["karaoke", "clean", "none"], default="karaoke")
    ap.add_argument("--transition", choices=["cut", "crossfade"], default="cut")
    ap.add_argument("--transition-duration", type=float, default=0.5)
    ap.add_argument("--model", default="medium")
    ap.add_argument("--workdir", default="/tmp/story_build")
    ap.add_argument("--cookies", default=None)
    args = ap.parse_args()

    os.makedirs(args.workdir, exist_ok=True)
    source_path = f"{args.workdir}/source.mp4"
    master_transcript = f"{args.workdir}/master_transcript.json"
    segments = json.load(open(args.segments))

    # Step 1: get the source locally
    dl_cmd = ["python3", f"{SCRIPT_DIR}/download_source.py", args.source, source_path]
    if args.cookies:
        dl_cmd += ["--cookies", args.cookies]
    run(dl_cmd)

    # Step 2: transcribe ONCE
    if args.caption_style != "none":
        run(["python3", f"{SCRIPT_DIR}/transcribe_full.py", source_path, master_transcript,
             "--model", args.model])

    # Step 3: cut + caption + crop each segment
    clip_paths = []
    for i, seg in enumerate(segments):
        label = seg.get("label", f"segment{i}")
        clip_out = f"{args.workdir}/clip_{i}_{label}.mp4"
        cmd = ["python3", f"{SCRIPT_DIR}/cut_and_caption_clip.py", source_path,
               master_transcript if args.caption_style != "none" else "/dev/null",
               clip_out, "--start", str(seg["start"]), "--end", str(seg["end"]),
               "--aspect", args.aspect, "--caption-style", args.caption_style]
        run(cmd)
        clip_paths.append(clip_out)

    # Step 4: join
    join_cmd = ["python3", f"{SCRIPT_DIR}/join_clips.py", args.output] + clip_paths + \
               ["--mode", args.transition, "--transition-duration", str(args.transition_duration)]
    run(join_cmd)

    print(f"\n✅ Story complete -> {args.output}")


if __name__ == "__main__":
    main()
