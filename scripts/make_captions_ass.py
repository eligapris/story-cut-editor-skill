#!/usr/bin/env python3
"""
Build an .ass subtitle file from the words.json produced by transcribe_words.py.

Two caption styles:

  karaoke  - short word-groups (default 4 words) with the currently-spoken
             word highlighted in an accent color. This is the "Hormozi-style"
             caption look used across most high-retention Shorts/Reels.
  clean    - one caption card per sentence/segment, plain bottom-third text,
             no per-word highlight. Better for calmer/longer-form clips.

Usage:
    python3 make_captions_ass.py WORDS.json OUT.ass \
        [--style karaoke|clean] [--words-per-card 4] \
        [--font "Arial Black"] [--fontsize 22] [--video-width 1080] [--video-height 1920]
"""
import argparse
import json


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},{fontsize},&H00FFFFFF,&H0000FFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,{outline},1,2,60,60,{marginv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


def group_words(words, words_per_card):
    groups = []
    for i in range(0, len(words), words_per_card):
        groups.append(words[i:i + words_per_card])
    return groups


def karaoke_line(group):
    """Build ASS text with \\k highlight tags so each word pops as it's spoken."""
    parts = []
    for w in group:
        dur_cs = max(1, int(round((w["end"] - w["start"]) * 100)))  # centiseconds
        word = w["word"].replace("{", "").replace("}", "")
        parts.append(f"{{\\k{dur_cs}}}{word}")
    return " ".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words_json")
    ap.add_argument("output_ass")
    ap.add_argument("--style", choices=["karaoke", "clean"], default="karaoke")
    ap.add_argument("--words-per-card", type=int, default=4)
    ap.add_argument("--font", default="Arial Black")
    ap.add_argument("--fontsize", type=int, default=22)
    ap.add_argument("--outline", type=int, default=3)
    ap.add_argument("--video-width", type=int, default=1080)
    ap.add_argument("--video-height", type=int, default=1920)
    ap.add_argument("--margin-v", type=int, default=220,
                     help="Distance from bottom edge, in script units. Raise this on 9:16 so captions clear the app UI/face.")
    args = ap.parse_args()

    with open(args.words_json) as f:
        data = json.load(f)

    events = []

    if args.style == "karaoke" and data.get("words"):
        for group in group_words(data["words"], args.words_per_card):
            if not group:
                continue
            start, end = group[0]["start"], group[-1]["end"]
            text = karaoke_line(group)
            events.append((start, end, text))
    else:
        for seg in data.get("segments", []):
            events.append((seg["start"], seg["end"], seg["text"]))

    with open(args.output_ass, "w") as f:
        f.write(ASS_HEADER.format(
            width=args.video_width, height=args.video_height,
            font=args.font, fontsize=args.fontsize,
            outline=args.outline, marginv=args.margin_v,
        ))
        for start, end, text in events:
            f.write(f"Dialogue: 0,{ts(start)},{ts(end)},Caption,,0,0,0,,{text}\n")

    print(f"[make_captions_ass] wrote {len(events)} caption cards -> {args.output_ass}")


if __name__ == "__main__":
    main()
