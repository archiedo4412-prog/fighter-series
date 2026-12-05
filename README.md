# YOU build this fighter

A 10-day interactive series for Instagram Reels and YouTube Shorts. Each day the top comment picks the fighter's next upgrade. On Day 10, Instagram's fighter fights YouTube's.

- `render.py`: draws the fighter, voices the script with Kokoro (free, local) and renders a 1080×1920 video.
- `series.py`: counts votes, tracks both fighters in `state.json`, and writes each day's script and caption.
- `RUNBOOK.md`: the steps the daily scheduled task follows.
- `videos/`: rendered videos. Instagram and YouTube fetch them from this public repository.

## YOU build this town

A second 10-day series: a blocky, isometric town where the top comment (Instagram and YouTube pooled) picks what gets built each day.

- `town_render.py`: draws the town and renders the day's video (reuses the voice, music and captions from `render.py`).
- `town_series.py`: counts votes, tracks the town in `town_state.json`, and writes each day's script and caption.
- `TOWN_RUNBOOK.md`: the daily steps.
