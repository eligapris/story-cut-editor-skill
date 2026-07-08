# Noise vs. Signal (Full-Video Clean Edit)

This is a different judgment task from `scoring-rubric.md`. That rubric picks the
*best few* moments for a highlight reel. This one is for keeping *almost everything*
and cutting only what doesn't earn its place — the output is still the whole video's
story, just tightened.

## What's noise (cut it)

- **Dead air** — long silences, dead pauses, "let me pull this up" waiting time
- **Filler** — "um," "uh," "so yeah," "okay so," false starts, stutter-repeats
  ("I I I think," "the the point is")
- **Redundant restatement** — saying the same point three different ways because the
  speaker was thinking out loud; keep the clearest version, cut the other two
- **Off-topic tangents** that don't serve the video's actual subject (a phone
  interruption, an aside about something unrelated) — unless the tangent is itself
  entertaining/valuable, which is a judgment call, not an automatic cut
- **Technical hiccups** — "wait can you hear me," app crashes/reloads that aren't the
  point of the video, retakes of the same line

## What's signal (keep it)

- Anything that advances the actual explanation, story, or demo
- The clearest single take of a point, even if the speaker said it multiple ways
- Reactions and asides that add personality without derailing the throughline
- Setup that's short but necessary for the next signal segment to make sense — don't
  over-cut to the point that remaining segments lose context

## Process

1. Run `scripts/detect_noise_candidates.py` to get a first-pass list of silence gaps,
   filler-only segments, and short fragments. Treat this as a draft, not a verdict —
   it catches the mechanical cases (silence, filler words) but not fluently-spoken
   off-topic tangents or redundant restatements, which still need a read-through.
2. Read the full transcript against that draft. Extend cuts to cover tangents/
   redundancy the script couldn't detect; pull back any cut that would remove context
   the next kept segment needs.
3. The remaining spans become `segments.json` for `build_story.py`, **in chronological
   order** (unlike highlight mode, do not reorder — this is a trimmed version of the
   same story, not a re-cut).
4. Use `--transition crossfade` rather than hard cuts for this mode. A full-video edit
   with dozens of cut points reads as jarring with hard cuts; a short crossfade
   (0.3-0.5s) smooths the seams without being noticeable as a "transition effect."
5. Sanity-check total runtime: if you've cut more than ~40% of the original, double
   check you haven't removed actual signal along with the noise — that ratio usually
   means real content got cut, not just dead air and filler.
