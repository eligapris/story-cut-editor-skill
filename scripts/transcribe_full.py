#!/usr/bin/env python3
"""
Word-level transcription of the FULL source video — the one and only transcription
pass in this pipeline. Every downstream clip's captions are sliced from this single
transcript; clips are never re-transcribed individually.

Why: re-transcribing a short cut clip in isolation gives Whisper less context than
transcribing the full audio, and it measurably produces more hallucinated/garbled
words (confirmed directly — same source audio, worse captions when transcribed as an
isolated 30-60s clip vs. sliced from the full-video transcript). Always transcribe once,
slice many times.

Also fixes the two failure modes that show up on long/accented/noisy talking-video audio:
  1. Fixed-length chunking mid-word -> silence-boundary chunking instead (ffmpeg silencedetect)
  2. condition_on_previous_text=True causing drift/repetition loops on long audio -> off

Usage:
    python3 transcribe_full.py SOURCE.mp4_or_wav OUTPUT.json [--model medium] [--language en]
"""
import argparse
import json
import subprocess
import sys


def to_wav(src, out_wav):
    subprocess.run(["ffmpeg", "-y", "-i", src, "-ar", "16000", "-ac", "1", out_wav],
                    capture_output=True, check=True)


def detect_silence(wav_path, noise_db=-30, min_dur=0.8):
    cmd = ["ffmpeg", "-i", wav_path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True).stderr
    starts, ends = [], []
    for line in out.splitlines():
        if "silence_start" in line:
            starts.append(float(line.split("silence_start:")[1].strip()))
        elif "silence_end" in line:
            ends.append(float(line.split("silence_end:")[1].split("|")[0].strip()))
    return list(zip(starts, ends))


def build_chunks(duration, silences, max_chunk=45.0, min_chunk=3.0):
    cut_points = [0.0]
    for s, e in silences:
        mid = (s + e) / 2
        if mid - cut_points[-1] >= min_chunk:
            cut_points.append(mid)
    cut_points.append(duration)
    chunks = []
    for a, b in zip(cut_points, cut_points[1:]):
        while b - a > max_chunk:
            chunks.append((a, a + max_chunk))
            a += max_chunk
        if b - a >= 0.3:
            chunks.append((a, b))
    return chunks


def get_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", path]
    return float(subprocess.run(cmd, capture_output=True, text=True).stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_media")
    ap.add_argument("output_json")
    ap.add_argument("--model", default="medium", help="tiny/base/small/medium/large-v3. medium is the floor for accented/noisy speech.")
    ap.add_argument("--language", default=None)
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    wav_path = "/tmp/_story_transcribe_full.wav"
    to_wav(args.input_media, wav_path)

    duration = get_duration(wav_path)
    silences = detect_silence(wav_path)
    chunks = build_chunks(duration, silences)
    print(f"[transcribe_full] {len(chunks)} chunk(s) over {duration:.1f}s", file=sys.stderr)

    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    words, segments_out = [], []
    for i, (a, b) in enumerate(chunks):
        chunk_wav = f"/tmp/_story_chunk_{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-i", wav_path, "-ss", str(a), "-t", str(b - a),
                         "-ar", "16000", "-ac", "1", chunk_wav], capture_output=True)
        segments, _ = model.transcribe(
            chunk_wav, word_timestamps=True,
            condition_on_previous_text=False,   # critical: prevents drift/repetition on long audio
            vad_filter=True, vad_parameters={"min_silence_duration_ms": 500},
            language=args.language,
        )
        for seg in segments:
            text = seg.text.strip()
            if not text:
                continue
            segments_out.append({"start": seg.start + a, "end": seg.end + a, "text": text})
            if seg.words:
                for w in seg.words:
                    words.append({"word": w.word.strip(), "start": w.start + a, "end": w.end + a})
        print(f"[transcribe_full] chunk {i+1}/{len(chunks)} done ({a:.1f}s-{b:.1f}s)", file=sys.stderr)
        subprocess.run(["rm", "-f", chunk_wav])

    subprocess.run(["rm", "-f", wav_path])
    with open(args.output_json, "w") as f:
        json.dump({"segments": segments_out, "words": words}, f, indent=2)
    print(f"[transcribe_full] wrote {len(words)} words, {len(segments_out)} segments -> {args.output_json}", file=sys.stderr)


if __name__ == "__main__":
    main()
