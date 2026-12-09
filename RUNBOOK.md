# Daily run: "YOU build this fighter"

Each day the robot team does one cycle. The scheduled task follows these steps in order.

## Setup (each fresh session)

```bash
pip install -q kokoro-onnx soundfile
mkdir -p assets/voice
curl -sSL -o assets/voice/kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
curl -sSL -o assets/voice/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

## 1. Count yesterday's votes (Comment replier)

`state.json` → `day` is the last day posted. For each platform with a post for that day:

- Instagram: Windsor.ai `get_data`, connector `instagram`, fields `comment_id, comment_text, comment_like_count, comment_timestamp, media_id`, `date_preset: last_7dT`, filter `media_id eq <posts[day].media_id>`.
- YouTube: Windsor.ai `get_data`, connector `youtube`, fields `comment_id, comment_video_id, comment_text, comment_like_count`, `date_preset: last_7dT`, filter `comment_video_id eq <posts[day].video_id>`.

Save the rows to `comments-<platform>.json`, then run `python3 series.py tally comments-<platform>.json`.
The winner is the most-liked valid vote. If there are no votes, the robots pick.
If YouTube has no post for that day yet, the YouTube fighter copies Instagram's pick.

## 2. Write and render (Script writer, Voicer, Brand Brain)

- Days 2–9: `python3 series.py spec <platform> <winner key> specs/day<N>-<platform>.json`, then
  `python3 render.py specs/day<N>-<platform>.json videos/day<N>-<platform>.mp4`.
- Day 10: `python3 series.py fight specs/day10.json`, then `python3 render.py specs/day10.json videos/day10.mp4`. The same video goes to both platforms.

## 3. Publish the file (Poster)

Commit `videos/` and push. The public link is `<video_base_url>/day<N>-<platform>.mp4` (raw GitHub).
Check that it answers 200 before posting. If Instagram rejects that link, retry once with `<video_base_url_alt>` (jsDelivr, served as video/mp4).

## 4. Post (Poster)

- Instagram: `execute_action create_video_post` with `video_url` and the caption from `python3 series.py caption instagram`. `share_to_feed: true`.
- YouTube: `execute_action upload_video`, `privacy_status: public`, `made_for_kids: false`, title `Day N/10: YOU build this fighter #Shorts`, and the description from `python3 series.py caption youtube`.

Record the new `media_id` and `video_id` in `state.json` under `posts[N]`. Then set `day = N`, commit and push.

## 5. Reply (Comment replier)

Reply to the winning comment on each platform, for example:
"Your pick won! Check out Day N to see it 🔥"

## Viewer idea question (end of every video)

When counting yesterday's comments, also pick ONE viewer idea for the fighter (a power, a look, a trick) that isn't already built in.
Keep it kid-friendly and short (at most 12 words, in the viewer's words where possible; skip names, links and anything rude).
Pass it as the last argument: `python3 series.py spec <platform> <key> <out.json> "<idea>"`. The video shows it on a "VIEWER IDEA" card and asks
"Should we add this as well? Comment yes or no!". Save it in state.json as `platforms.<platform>.asked_idea` = {"text", "comment_id", "day"}.
Next day, read the yes/no comments: if yes wins (or nobody says no), build it in as a perk with `"from": <comment_id>` and thank that viewer.
If there are no ideas in the comments, leave the argument out.

## YouTube has its own fighter

The owner turned YouTube back on (5 Dec 2026). YouTube builds a DIFFERENT fighter from its own comments (Day 1: Wizard, while Instagram picked Robot), so the two videos are never the same.
Each day count YouTube's votes on its latest public video, render `day<N>-youtube.mp4` and upload it (step 4). The Day 1 YouTube video stays private.
YouTube's upload limit is shared with the Myth or Fact and UNIT 7 uploads. If the limit is used up, put the day under `platforms.youtube.pending` and upload it on the next run.

## When to post

The run fires at 00:05 Pacific, right after YouTube's daily upload limit resets (7:05pm Sydney time, where the owner lives).
1. First, if `platforms.youtube.pending` lists a video, upload it to YouTube (a day YouTube missed) and move it into `posts`. Do this even if no new day is due.
2. Post a new day only when today's date in `date_zone` (Australia/Sydney) is on or after `next_post_date`. After posting, set `next_post_date` to tomorrow's Sydney date.

## Stop rules

- Stop after Day 10 is posted.
- If posting fails, don't retry blindly. Read the error, fix it once, and tell the owner if it still fails.
- Never delete posts or comments.

## YouTube uploads go through Buffer (from 9 Dec 2026)

Windsor's trial plan allows only 1 YouTube upload a day, so all YouTube uploads (fs, mf, u7) go through the Buffer connector.
Windsor still does Instagram posts, comment reads and replies.
- Buffer organization "My organization" 6af860adb734c24f5ac8a6d3; YouTube channel Clippziller 6af8612062b70b94b02cd3c7.
- `upload_asset` with the raw GitHub video URL (name it e.g. fs5-youtube.mp4), then `create_post` with schedulingType automatic,
  mode shareNow, assets [{video:{id}}], text = description, metadata.youtube {type "short", title, categoryId "22" (or "1" for u7),
  privacy "public", madeForKids false}. Then `get_post` for externalLink (the YouTube URL) and record the video id.
- If Buffer fails, fall back to Windsor upload_video once.
- Short names: fs = fighter series, mf = Myth or Fact, ts = town series, u7 = UNIT 7.
- Buffer is for YouTube ONLY. Never post to the TikTok (clipziller1221) or Instagram (tufftung6741) channels in Buffer: the owner said to leave them. Instagram posts go through Windsor only.
