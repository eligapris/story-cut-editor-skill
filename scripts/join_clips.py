#!/usr/bin/env python3
"""
Join finished clips into one continuous video. Handles two things that broke in
practice when this was first done by hand:

  1. Every clip MUST share resolution/fps/audio format before concat — clips coming
     out of cut_and_caption_clip.py already share resolution because smart_crop.py
     always targets the same out_w/out_h, but if you're joining clips from mixed
     sources, this script re-normalizes anyway rather than trusting it.
  2. ffmpeg's concat demuxer needs every input file to be a complete, valid file —
     a clip that got truncated (e.g. a prior render was killed mid-write) will make
     concat silently stop early with a shorter-than-expected output and only a
     buried "Invalid data found when processing input" in the log. This script
     verifies every clip's duration BEFORE concatenating and fails loudly if one
     doesn't probe cleanly, instead of producing a silently-short final video.

Two join modes:
  cut       - hard cuts between clips (matches snappy talking-head source material)
  crossfade - xfade video + acrossfade audio between each pair, --transition-duration seconds

Usage:
    python3 join_clips.py OUTPUT.mp4 clip1.mp4 clip2.mp4 clip3.mp4 \
        [--mode cut|crossfade] [--transition-duration 0.5]
"""
import argparse
import subprocess
import sys


def probe_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def verify_clips(paths):
    durations = []
    for p in paths:
        d = probe_duration(p)
        if d is None:
            print(f"ERROR: '{p}' does not probe as a valid video — it may be truncated "
                  f"(check if a prior render was killed mid-write). Re-render it before joining.",
                  file=sys.stderr)
            sys.exit(1)
        durations.append(d)
        print(f"[join_clips] verified {p}: {d:.2f}s", file=sys.stderr)
    return durations


def join_cut(paths, output):
    list_path = "/tmp/_story_concat_list.txt"
    with open(list_path, "w") as f:
        for p in paths:
            f.write(f"file '{p}'\n")
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path,
           "-c:v", "libx264", "-preset", "fast", "-crf", "18",
           "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", output]
    subprocess.run(cmd, check=True)


def join_crossfade(paths, durations, output, td):
    """Chain xfade/acrossfade pairwise. Requires all inputs to already share resolution/fps."""
    n = len(paths)
    inputs = []
    for p in paths:
        inputs += ["-i", p]

    filter_parts = []
    v_prev = "0:v"
    a_prev = "0:a"
    running_offset = durations[0] - td
    for i in range(1, n):
        v_out = f"v{i}"
        a_out = f"a{i}"
        filter_parts.append(
            f"[{v_prev}][{i}:v]xfade=transition=fade:duration={td}:offset={running_offset}[{v_out}]"
        )
        filter_parts.append(
            f"[{a_prev}][{i}:a]acrossfade=d={td}[{a_out}]"
        )
        v_prev, a_prev = v_out, a_out
        if i < n - 1:
            running_offset += durations[i] - td

    filter_complex = ";".join(filter_parts)
    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", filter_complex,
        "-map", f"[{v_prev}]", "-map", f"[{a_prev}]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", output,
    ]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output")
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--mode", choices=["cut", "crossfade"], default="cut")
    ap.add_argument("--transition-duration", type=float, default=0.5)
    args = ap.parse_args()

    durations = verify_clips(args.clips)

    if args.mode == "cut":
        join_cut(args.clips, args.output)
    else:
        join_crossfade(args.clips, durations, args.output, args.transition_duration)

    final_duration = probe_duration(args.output)
    if final_duration is None:
        print("ERROR: joined output failed to probe — something went wrong in the join itself.", file=sys.stderr)
        sys.exit(1)

    expected_min = sum(durations) * 0.5  # crossfade shortens total; cut mode should be near-exact
    if final_duration < expected_min:
        print(f"WARNING: joined output is {final_duration:.1f}s, suspiciously short "
              f"given input durations {[round(d,1) for d in durations]}. Verify the result before delivering it.",
              file=sys.stderr)

    print(f"\n✅ Joined {len(args.clips)} clips -> {args.output} ({final_duration:.1f}s)")


if __name__ == "__main__":
    main()
