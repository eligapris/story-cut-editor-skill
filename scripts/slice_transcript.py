#!/usr/bin/env python3
"""
Slice a time range out of the master transcript (from transcribe_full.py) and shift
timestamps to be relative to that clip's own start — so make_captions_ass.py can
caption each cut clip without ever re-running Whisper.

Usage:
    python3 slice_transcript.py MASTER.json START END OUTPUT.json
"""
import json
import sys


def main():
    src, start, end, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    data = json.load(open(src))

    words = [
        {"word": w["word"], "start": w["start"] - start, "end": w["end"] - start}
        for w in data["words"] if start <= w["start"] < end
    ]
    segments = [
        {"start": max(0, s["start"] - start), "end": s["end"] - start, "text": s["text"]}
        for s in data["segments"] if s["start"] < end and s["end"] > start
    ]
    json.dump({"words": words, "segments": segments}, open(out, "w"), indent=2)
    print(f"[slice_transcript] {len(words)} words, {len(segments)} segments -> {out}")


if __name__ == "__main__":
    main()
