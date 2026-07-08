# Finding the Moments That Matter

This is the judgment step in the pipeline — no script automates it, because it requires
actually understanding what's being said and shown. Read the full master transcript
(from `transcribe_full.py`) alongside the visual scene map (sample frames every
20-40s across the source, per the `video-analyzer` skill) and score candidate windows
against these four dimensions:

1. **Emotional intensity** — does the speaker's energy spike here (surprise, frustration,
   excitement, conviction)? Cross-reference against the visuals: expressive
   reactions/gestures are a strong signal a moment will read well on camera.
2. **Surprise / payoff** — is there a reveal, a before/after, a number that lands
   differently than expected, a turn in the story? Payoff moments (a stat card, a
   grade changing, a live demo actually working) outperform pure explanation.
3. **Quotability** — could this line stand alone as a caption or pull-quote without
   the surrounding context? If you'd screenshot the sentence, it scores well here.
4. **Actionable / concrete value** — does this segment teach or show something
   specific (a feature, a technique, a warning) rather than talk in generalities?

## Practical process

1. Read the whole transcript once, start to finish, without stopping to cut anything.
2. Mark every window where 2+ of the above dimensions are clearly present.
3. Check each marked window against the visual scene map — does the screen content
   support it (a demo, a reaction, a graph), or is it a static/quiet moment that reads
   worse on camera than it reads on paper?
4. Keep windows self-contained: a viewer with zero other context should be able to
   follow the clip start-to-finish. Prefer trimming to a clean sentence boundary over
   cutting mid-thought, even if it costs a couple seconds.
5. Pick 3-6 windows, each 20-90s. More than that and the joined video stops being a
   tight "summary" and starts being a re-edit of the whole thing.
6. Order them for narrative flow when building the joined story — chronological source
   order is a reasonable default, but a hook moment from later in the source can work
   well pulled to the front.

## What to exclude, always

- **Third-party copyrighted material that happens to be on screen or in the audio** —
  e.g. the speaker narrating over a clip from someone else's video, reading text from
  an article at length, or playing a copyrighted song. Paraphrasing the speaker's own
  commentary is fine; cutting a clip whose main content is someone else's copyrighted
  work is not, regardless of how good the moment is.
- **Segments where the "moment" only works with missing context** — if it needs a
  paragraph of your own explanation bolted on to make sense, it's not a clip, it's a
  worse version of the full video.
- **Filler / scene-setting with no payoff** — "let me pull this up," "okay so now
  we're going to," throat-clearing. Cut around it, not through it.
