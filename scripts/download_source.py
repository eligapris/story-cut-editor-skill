#!/usr/bin/env python3
"""
Download a source video (YouTube or any yt-dlp-supported site) as a local mp4,
or accept a local file path directly — first stage of the story-cut-editor pipeline.

Usage:
    python3 download_source.py "https://youtu.be/XXXX" /tmp/story/source.mp4
    python3 download_source.py /path/to/local/file.mp4 /tmp/story/source.mp4  # just copies/normalizes container

Before running this on a URL: confirm the user owns the content or has rights to
repurpose it. This is a mechanical download step, not a rights check — the SKILL.md
governs when it's appropriate to call this.
"""
import argparse
import os
import shutil
import subprocess
import sys


def is_url(s):
    return s.startswith("http://") or s.startswith("https://")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="URL (yt-dlp supported) or local file path")
    ap.add_argument("output", help="Output mp4 path")
    ap.add_argument("--cookies", default=None, help="Path to cookies.txt if the platform requires auth")
    ap.add_argument("--max-height", type=int, default=1080)
    args = ap.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    if not is_url(args.source):
        if not os.path.exists(args.source):
            print(f"ERROR: local file not found: {args.source}", file=sys.stderr)
            sys.exit(1)
        shutil.copy(args.source, args.output)
        print(f"[download_source] copied local file -> {args.output}")
        return

    cmd = [
        "yt-dlp", "--no-check-certificate",
        "--format", f"bestvideo[height<={args.max_height}][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--output", args.output,
        "--merge-output-format", "mp4",
    ]
    if args.cookies:
        cmd += ["--cookies", args.cookies]
    cmd.append(args.source)

    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout[-2000:], file=sys.stderr)
    if result.returncode != 0:
        stderr = result.stderr
        print(stderr[-2000:], file=sys.stderr)
        if "Sign in to confirm" in stderr or "429" in stderr:
            print(
                "\n[download_source] BLOCKED by platform bot-detection.\n"
                "Do not retry with spoofed clients/headers — that doesn't reliably work from\n"
                "data-center IPs and isn't worth escalating. Two real options:\n"
                "  1. Get a cookies.txt from the user (see references/cookie-export.md) and pass --cookies\n"
                "  2. Ask the user to download the file themselves and upload it directly\n",
                file=sys.stderr,
            )
        sys.exit(1)

    print(f"[download_source] downloaded -> {args.output}")


if __name__ == "__main__":
    main()
