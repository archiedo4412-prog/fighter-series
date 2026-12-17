# Daily run: "YOU build this dragon" (ds)

Replaces the fighter series in its daily slot. Same idea (the top comment picks the next upgrade), but:
one dragon for everyone (YouTube and Instagram votes count together), shorter videos (~17-25 s), and a
new renderer (`render.py`: Skia vector art, camera moves, particles, breath effects, option cards that
preview each choice, music and sound effects).

## Setup (each fresh session)

```bash
apt-get install -y -q libegl1 libgl1        # skia needs these
pip install -q skia-python kokoro-onnx soundfile
cd /home/user/fighter-series && mkdir -p assets/voice
curl -sSL -o assets/voice/kokoro-v1.0.int8.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
curl -sSL -o assets/voice/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

## Each day (work in /home/user/fighter-series/dragon)

1. `state.json` → `day` is the last day posted. Read yesterday's comments on BOTH posts in `posts[day]`
   (Windsor get_data: YouTube `comment_id, comment_video_id, comment_text, comment_like_count`, filter on the video id;
   Instagram `comment_id, comment_text, comment_like_count, media_id`, filter on the media id; date_preset last_7dT).
   Save them to `comments-yt.json` / `comments-ig.json` and run `python3 series.py tally comments-yt.json comments-ig.json`.
   Check it against the comments yourself. Most-liked valid vote wins; no votes: the builders pick.
2. `python3 series.py spec <key> specs/day<N>.json` (Day 1: key `-`), then
   `python3 render.py specs/day<N>.json videos/day<N>.mp4`. Look at a few frames
   (`python3 render.py specs/day<N>.json x --still 1,4,8,12 sheet.png`).
3. Before changing state, save `python3 series.py title` and `python3 series.py caption`.
   Commit and push; check `<video_base_url>/day<N>.mp4` answers 200.
4. Post the same video to:
   - Instagram: Windsor `instagram_create_video_post` (account 17841432144021348), caption, share_to_feed true.
   - YouTube: Buffer (org 6af860adb734c24f5ac8a6d3, channel 6af8612062b70b94b02cd3c7, shareNow, type short,
     categoryId "1", privacy public, madeForKids false, title from step 3). If Buffer hits its daily limit,
     use Windsor `youtube_upload_video` (account 155288, category_id "1"). Never publish an errored Buffer post.
5. `python3 series.py advance specs/day<N>.json youtube=<video id> instagram=<media id> next=<tomorrow, Adelaide>`, commit, push.
6. Reply to the winning comment: "Your pick won! Check out Day <N> to see it 🐉".
   Reply to good ideas in the comments too: the owner likes viewers' ideas being noticed.

Day 10 is the finale (its name is revealed, then it asks what to build next). After it, stop.
