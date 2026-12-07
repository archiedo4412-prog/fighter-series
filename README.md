# YOU build this fighter

A 10-day interactive series for Instagram Reels and YouTube Shorts. Each day the top comment picks the fighter's next upgrade. On Day 10, Instagram's fighter fights YouTube's.

- `render.py`: draws the fighter, voices the script with Kokoro (free, local) and renders a 1080×1920 video.
- `series.py`: counts votes, tracks both fighters in `state.json`, and writes each day's script and caption.
- `RUNBOOK.md`: the steps the daily scheduled task follows.
- `videos/`: rendered videos. Instagram and YouTube fetch them from this public repository.

## Myth or Fact?

A second series in `myth-or-fact/`: a daily facts quiz hosted by the robot. See `myth-or-fact/README.md`.

## Short names (the owner uses these)

- **fs<N>** = fighter series, day N (e.g. fs4 = Day 4)
- **ts<N>** = town series, day N (made in the separate "Roblox town videos" session)
- **mf<N>** = Myth or Fact, episode N
