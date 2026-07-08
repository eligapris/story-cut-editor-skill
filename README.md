# Story Cut Editor

**Repository:** [github.com/eligapris/story-cut-editor-skill](https://github.com/eligapris/story-cut-editor-skill)

An agent skill for **Cursor**, **Claude Code**, **Codex**, **Qwen Code**, and any skills-compatible agent. Turn a long-form video (YouTube URL via yt-dlp or a local file) into one tightly edited highlight or summary: find the moments that matter, cut them, caption them, crop for mobile, and join into a single story.

**Skill id:** `story-cut-editor`

---

## What it does

- **Mode A — Viral highlights:** 3–6 best self-contained moments, scored and joined with hard cuts
- **Mode B — Mobile reformat:** vertical crop (`9:16`, `1:1`, `4:5`) with face-priority + blur-pad fallback
- **Mode C — Full-video clean edit:** remove filler/dead air, keep signal in chronological order with crossfades
- **Transcribe once, slice many:** one Whisper pass; captions sliced from master transcript (no per-clip re-transcribe)
- **Join with verification:** checks every clip before concat so truncated renders fail loudly

Pipeline: **source → transcribe → pick segments (agent judgment) → cut/caption/crop → join**

---

## Prerequisites

| Component | Requirement |
|-----------|-------------|
| Agent | Cursor, Claude Code, Codex, Qwen Code, or any skills-compatible agent |
| ffmpeg | Required for cut, caption, join |
| yt-dlp | For URL downloads (`pip install yt-dlp`) |
| Python 3 | Scripts in `scripts/` |
| Whisper | Used by `transcribe_full.py` (see script for model install) |

Clone the full repo (below) when you need `scripts/` and `references/` on disk. `npx skills add` installs `SKILL.md` for agent chat use.

---

## Installation

### Skills CLI (`npx skills`)

```bash
npx skills add eligapris/story-cut-editor-skill -g -y \
  -a cursor -a claude-code -a qwen-code -a codex
```

| Flag | Purpose |
|------|---------|
| `-g` | Install globally (user-level, all projects) |
| `-y` | Skip confirmation prompts |
| `-a` | Target agents (pin the ones you use; omit to install to all detected agents) |

**Verify / update:**

```bash
npx skills check
npx skills update
```

> Prefer `npx skills add` (above). `npx skills find` may not show this skill until skills.sh indexes enough install telemetry.

### Git clone (includes scripts)

**Cursor**

```bash
git clone https://github.com/eligapris/story-cut-editor-skill.git ~/.cursor/skills/story-cut-editor
```

**Claude Code**

```bash
git clone https://github.com/eligapris/story-cut-editor-skill.git ~/.claude/skills/story-cut-editor
```

**Codex**

```bash
git clone https://github.com/eligapris/story-cut-editor-skill.git ~/.codex/skills/story-cut-editor
```

**Qwen Code**

```bash
git clone https://github.com/eligapris/story-cut-editor-skill.git ~/.qwen/skills/story-cut-editor
```

Directory name should be `story-cut-editor` to match `SKILL.md` `name: story-cut-editor`.

---

## Quick start (usage)

### 1. Ask your agent

```text
Turn this YouTube video into a 9:16 highlight reel with captions
```

```text
Cut the best 5 moments from this podcast and join them into one recap
```

```text
Remove dead air and filler but keep the full story in order
```

### 2. Manual pipeline (after clone)

**Download source**

```bash
python3 scripts/download_source.py "https://youtu.be/XXXX" /tmp/story/source.mp4
# YouTube bot-detection? Use --cookies cookies.txt — see references/cookie-export.md
```

**Transcribe once**

```bash
python3 scripts/transcribe_full.py /tmp/story/source.mp4 /tmp/story/master_transcript.json --model medium
```

**Pick segments** — agent reads transcript + `references/scoring-rubric.md` (Mode A) or `references/noise-vs-signal.md` (Mode C), writes `segments.json`:

```json
[
  {"start": 656, "end": 706, "label": "stat_reveal"},
  {"start": 396, "end": 460, "label": "user_story"}
]
```

**Build story (orchestrator)**

```bash
python3 scripts/build_story.py "SOURCE_URL_or_path" OUTPUT.mp4 \
  --segments segments.json \
  --aspect 9:16 --caption-style karaoke --transition cut
```

### 3. Modes at a glance

| Mode | Use when | Join style |
|------|----------|------------|
| **A — Highlights** | Best moments, viral reel | Hard cuts (`--transition cut`) |
| **B — Reframe** | Vertical/TikTok crop only | Any (orthogonal to selection) |
| **C — Clean edit** | Remove noise, keep full arc | Crossfade (`--transition crossfade`) |

---

## Scripts

| Script | Purpose |
|--------|---------|
| `download_source.py` | yt-dlp URL or copy local file |
| `transcribe_full.py` | Single Whisper pass → master transcript |
| `detect_noise_candidates.py` | Draft silence/filler spans (Mode C) |
| `cut_and_caption_clip.py` | Cut segment + captions + smart crop |
| `join_clips.py` | Verify + concatenate clips |
| `build_story.py` | End-to-end orchestrator once segments exist |
| `smart_crop.py` | Face-priority crop with blur-pad fallback |
| `make_captions_ass.py` / `slice_transcript.py` | Caption helpers |

---

## References

| Doc | Topic |
|-----|--------|
| [`references/scoring-rubric.md`](references/scoring-rubric.md) | Picking highlight moments (Mode A) |
| [`references/noise-vs-signal.md`](references/noise-vs-signal.md) | What to cut in full-video edits (Mode C) |
| [`references/cookie-export.md`](references/cookie-export.md) | YouTube cookies when bot-detection blocks download |

Full workflow: [`SKILL.md`](SKILL.md)

---

## Rights & limitations

- Confirm the user owns the content or has rights to repurpose before downloading URLs.
- YouTube bot-detection is IP-based — use cookies or a local upload when blocked.
- Whisper accuracy drops on heavy accents/noise; spot-check captions before delivery.
- Face crop uses Haar cascades — blur-pad fallback when no face is detected.

---

## License

Part of the eligapris agent skills collection — Cursor · Claude Code · Codex · Qwen Code.
