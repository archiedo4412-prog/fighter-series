# Myth or Fact? (season 1)

A robot host reads three claims. Viewers get a 3-second countdown to guess, then the answer is stamped MYTH or FACT with a one-line explanation. Viewers comment their score out of 3. One episode a day, 50–58 seconds each.

Render one episode: `python3 myth.py <n> myth-or-fact/videos/ep<n>.mp4`. Claims and explanations are in `episodes.json`.

## Daily upload (YouTube)

1. Read `state.json`. If `next_ep` is past `last_ep`, the season is over: stop.
2. Upload `<video_base_url>/ep<next_ep>.mp4` with Windsor.ai `upload_video` (YouTube account 155288):
   - title: `Myth or Fact? #<n> 🤖 Can you get 3 out of 3? #Shorts`
   - description: `Three claims. One robot. Myth or fact? You get 3 seconds for each. Comment your score out of 3 👇 New episode every day.\n\n#mythorfact #facts #quiz #didyouknow #shorts`
   - tags: myth or fact, facts, quiz, did you know, shorts
   - privacy_status public, made_for_kids false
3. Save the video id under `posts[n]`, add 1 to `next_ep`, commit and push.
