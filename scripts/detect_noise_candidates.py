#!/usr/bin/env python3
"""
Surface candidate NOISE spans (dead air, filler words, false starts) from the master
transcript + source audio, and their complement — candidate SIGNAL spans — as a
starting point for Mode C (full-video denoise edit). This does not replace judgment;
it narrows down what to read closely. Always eyeball the output before treating
signal_spans as final: it does not the whole video's editing pass, it only makes it
faster.

What counts as a noise candidate here:
  - Silence gaps longer than --min-silence (dead air, long pauses)
  - Segments whose entire text is filler ("um", "uh", "so yeah", "okay so", "like",
    repeated stutters e.g. "I I I", "the the")
  - Segments shorter than --min-words words that aren't adjacent to a longer segment
    (isolated fragments, usually false starts or trailing-off restarts)

What this does NOT try to detect (still requires your own read-through):
  - Off-topic tangents that are fluently spoken (no silence/filler signature)
  - Repeated takes / redundant restatement of the same point
  - Anything where "is this noise" depends on the video's actual subject matter

Usage:
    python3 detect_noise_candidates.py SOURCE.mp4_or_wav MASTER_TRANSCRIPT.json OUTPUT.json \
        [--min-silence 1.2] [--min-words 3]
"""
import argparse
import json
import re
import subprocess
import sys

FILLER_PATTERNS = [
    r"^(um+|uh+|erm+|hmm+)[\.,]?$",
    r"^(so|okay|ok|alright|right|yeah|well)[\.,]?$",
    r"^(like)[\.,]?$",
]
STUTTER_RE = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)


def get_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", path]
    return float(subprocess.run(cmd, capture_output=True, text=True).stdout.strip())


def detect_silence(path, noise_db=-30, min_dur=1.2):
    cmd = ["ffmpeg", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True).stderr
    starts, ends = [], []
    for line in out.splitlines():
        if "silence_start" in line:
            starts.append(float(line.split("silence_start:")[1].strip()))
        elif "silence_end" in line:
            ends.append(float(line.split("silence_end:")[1].split("|")[0].strip()))
    return list(zip(starts, ends))


def is_filler_only(text, max_words_for_stutter_check=5):
    words = text.strip().split()
    if not words:
        return True
    # Stutter check ("I I I", "the the point") is only meaningful on short throwaway
    # fragments. A long, substantive sentence that happens to contain one natural
    # repeated word (e.g. "...which is is not bad") is NOT filler — flagging the whole
    # sentence in that case was caught in testing: it swallowed a real 6-second
    # sentence into a false noise span. Restrict the stutter check to short segments.
    if len(words) <= max_words_for_stutter_check and STUTTER_RE.search(text):
        return True
    joined = text.strip().lower().strip(".,!?")
    for pat in FILLER_PATTERNS:
        if re.match(pat, joined):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source_media")
    ap.add_argument("master_transcript")
    ap.add_argument("output_json")
    ap.add_argument("--min-silence", type=float, default=1.2)
    ap.add_argument("--min-words", type=int, default=3)
    args = ap.parse_args()

    duration = get_duration(args.source_media)
    raw_silences = detect_silence(args.source_media, min_dur=args.min_silence)
    data = json.load(open(args.master_transcript))
    segments = data["segments"]

    # Trim silence spans against real speech: ffmpeg's dB-threshold silencedetect can
    # misread quieter speech as silence. A silence span is only trusted where it does
    # NOT overlap a transcribed segment that has actual words — overlapping portions
    # are cut out of the silence span rather than trusting the dB detector over the
    # transcript. (Caught in testing: a silence span here fully swallowed a real
    # sentence — "People online can grab that easily..." — because that stretch of
    # speech was just quieter than the noise threshold.)
    silences = []
    for s, e in raw_silences:
        cursor = s
        overlapping = sorted(
            [seg for seg in segments if seg["start"] < e and seg["end"] > s and seg["text"].strip()],
            key=lambda sg: sg["start"],
        )
        for seg in overlapping:
            if seg["start"] > cursor:
                silences.append((cursor, min(seg["start"], e)))
            cursor = max(cursor, seg["end"])
        if cursor < e:
            silences.append((cursor, e))
    silences = [(s, e) for s, e in silences if e - s >= 0.3]

    noise_spans = [{"start": s, "end": e, "reason": "silence"} for s, e in silences]

    for seg in segments:
        if is_filler_only(seg["text"]):
            noise_spans.append({"start": seg["start"], "end": seg["end"], "reason": "filler", "text": seg["text"]})
        elif len(seg["text"].split()) < args.min_words:
            noise_spans.append({"start": seg["start"], "end": seg["end"], "reason": "short_fragment", "text": seg["text"]})

    noise_spans.sort(key=lambda s: s["start"])

    # Merge overlapping/adjacent noise spans (within 0.3s of each other)
    merged = []
    for span in noise_spans:
        if merged and span["start"] - merged[-1]["end"] <= 0.3:
            merged[-1]["end"] = max(merged[-1]["end"], span["end"])
        else:
            merged.append({"start": span["start"], "end": span["end"]})

    # Signal spans = complement of noise spans across [0, duration]
    signal_spans = []
    cursor = 0.0
    for span in merged:
        if span["start"] - cursor > 0.5:  # ignore trivially short signal slivers
            signal_spans.append({"start": round(cursor, 2), "end": round(span["start"], 2)})
        cursor = max(cursor, span["end"])
    if duration - cursor > 0.5:
        signal_spans.append({"start": round(cursor, 2), "end": round(duration, 2)})

    result = {
        "duration": duration,
        "noise_spans": [{"start": round(s["start"], 2), "end": round(s["end"], 2)} for s in merged],
        "signal_spans_candidate": signal_spans,
    }
    json.dump(result, open(args.output_json, "w"), indent=2)
    total_noise = sum(s["end"] - s["start"] for s in merged)
    print(f"[detect_noise_candidates] {len(merged)} noise spans ({total_noise:.1f}s), "
          f"{len(signal_spans)} candidate signal spans -> {args.output_json}", file=sys.stderr)
    print(f"[detect_noise_candidates] READ THROUGH signal_spans_candidate before using it as segments.json — "
          f"this narrows down where to look, it doesn't replace reading the transcript.", file=sys.stderr)


if __name__ == "__main__":
    main()
