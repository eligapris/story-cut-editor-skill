# Exporting YouTube Cookies for yt-dlp

Needed when the sandbox gets YouTube's "Sign in to confirm you're not a bot" wall on an
otherwise public video. The user's own browser has a logged-in session; yt-dlp just needs
that session's cookies handed to it as a file.

## Easiest: browser extension

1. Install a cookie-export extension for their browser, e.g. "Get cookies.txt LOCALLY"
   (Chrome/Edge) or "cookies.txt" (Firefox).
2. Log into youtube.com normally in that browser.
3. Click the extension while on any youtube.com tab → export/download `cookies.txt`.
4. Upload that file here (or place it where the sandbox can read it).

## Then use it

```bash
yt-dlp --no-check-certificate --cookies /path/to/cookies.txt "URL"
```

## Notes

- The cookies file contains an active session — treat it like a password. Don't keep it
  around longer than needed; delete it after the download finishes.
- If yt-dlp is running on the user's own machine (not this sandbox), `--cookies-from-browser
  chrome` (or `firefox`/`edge`/`brave`/`safari`) skips the export step entirely and reads
  the browser's cookie store directly.
- Cookies expire — if downloads that used to work start failing again, the session likely
  needs re-exporting.
