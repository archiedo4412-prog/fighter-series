# Daily run: "YOU build this town" (ts)

Moved into the main branch and the "social media reels" session on 9 Dec 2026. Each day responds to the previous day's comments (ts3 uses the votes on ts2, and so on).

A 10-day series. It's one blocky town, built by Instagram and YouTube together: votes from both platforms are pooled, and the same video goes to both.
Each day reveals yesterday's pick and asks the next question:

| Day asked | Slot | Options |
|---|---|---|
| 1 | first shop | Pizza place, Burger diner, Ice cream shop, Toy store |
| 2 | rescue team | Fire station, Police station, Hospital, Superhero HQ |
| 3 | fun place | Skate park, Water park, Arcade, Haunted house |
| 4 | way to travel | Train station, Helipad, Boat dock, Race track |
| 5 | mayor's house | Mansion, Treehouse, Castle, Skyscraper |
| 6 | look (theme) | Snow town, Beach town, Neon city, Candy land |
| 7 | secret | Volcano, Crashed UFO, Gold mine, Giant robot |
| 8 | landmark | Ferris wheel, Golden statue, Clock tower, Lighthouse |
| 9 | name | Blockville, Brickton, Cubetown, Pixel Bay |

Day 10 reveals the name and shows the finished town.

## Setup (each fresh session)

Same as `RUNBOOK.md`: install `kokoro-onnx soundfile` and download the two Kokoro files into `assets/voice/`.

## 1. Count yesterday's votes

`town_state.json` → `day` is the last day posted. Fetch comments on that day's posts (`posts[day]`) the same way as `RUNBOOK.md` step 1,
saving them to `comments-town-instagram.json` and `comments-town-youtube.json`. Then:

    python3 town_series.py tally comments-town-instagram.json comments-town-youtube.json

The winner is the most-liked valid vote across both platforms. If there are no votes, the builders pick.

## 2. Write and render

    python3 town_series.py spec <winner key> specs/town-day<N>.json
    python3 town_render.py specs/town-day<N>.json videos/town-day<N>.mp4

(Day 1 was made with `python3 town_series.py day1 specs/town-day1.json`.)
To check what the town looks like without rendering a video: `python3 town_render.py --still specs/town-day<N>.json out.png`.

## 3. Publish and post

Commit `videos/` and push. The link is `<video_base_url>/town-day<N>.mp4` (check that it answers 200; `video_base_url_alt` is the fallback).

- Instagram: not used so far (ts1 and ts2 went to YouTube only). Only post ts to Instagram (via Windsor) if the owner asks.
- YouTube: through Buffer (see RUNBOOK.md, "YouTube uploads go through Buffer"), privacy public, not made for kids, title `Day N/10: YOU build this town #Shorts`, and the description from `python3 town_series.py caption youtube`.

Record `media_id` and `video_id` under `posts[N]`, set `day = N` and `next_post_date` to tomorrow, then commit and push.

## 4. Reply

Reply to the winning comment: "Your pick won! Check out Day N to see it built 🏗️"

## Stop rules

Same as `RUNBOOK.md`: post only on or after `next_post_date`, stop after Day 10, don't retry failed posts blindly, and never delete posts or comments.
