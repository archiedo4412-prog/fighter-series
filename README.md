# YOU build this fighter

A 10-day interactive series for Instagram Reels and YouTube Shorts. Each day the top comment picks the fighter's next upgrade. On Day 10, Instagram's fighter fights YouTube's.

- `render.py`: draws the fighter, voices the script with Kokoro (free, local) and renders a 1080×1920 video.
- `series.py`: counts votes, tracks both fighters in `state.json`, and writes each day's script and caption.
- `RUNBOOK.md`: the steps the daily scheduled task follows.
- `videos/`: rendered videos. Instagram and YouTube fetch them from this public repository.
