# Brief for each scheduled run

Morning run fills 09:30, 12:30 and 15:30. Afternoon run fills 18:30 and 21:30.

1. Search the last 24 hours of entertainment, business and tech news, plus what is trending.
   List about 20 stories. Aim for roughly half entertainment, a quarter business, a quarter tech and culture.
2. Keep the stories most people would send to a friend. Drop anything used in the last 60 days (see `posts/`).
   Take ideas from the news, never slides, captions or images from another page.
3. Confirm each number, name and date with two independent sources. If they disagree, drop the story.
   No rumours, health claims, deaths under dispute, or claims about someone's private life.
4. Write 8 to 10 slides that make people need the next one.
   - Plain English first. A 12-year-old should understand every slide on the first read, without the caption.
     Name the person, the thing and the number. No riddles, metaphors or vague lines
     (bad: "Zendaya disappeared into 4 movies"; good: "Zendaya was in 4 movies this year. They made $4.9 billion").
   - Slide 1 is the hook, 4 to 12 words: a clear, surprising fact that makes people want the details.
     Wordplay only when the meaning is still obvious.
   - Create curiosity with a direct question, then answer it on the next slide ("Another star was in both movies. Can you guess who?").
   - One idea per slide, under 14 words. End about every second slide on an open question or a turn ("But she wasn't alone").
   - In about one post in three, add a mystery: hide a person or answer on one slide and reveal it on the next.
   - The tease must be true and answered inside the post. Never hint at a death, illness, breakup, crime or scandal
     that did not happen, and never frighten fans with something false. Meta demotes clickbait and withheld answers.
   - Use at most one real quote slide: `"by": "Name"` on the slide. Copy the words exactly, under 15 words, from a
     published interview, and put its link in `sources`. Never invent or tidy up a quote.
   - The last slide is the follow line. The program fills in the words from `closers`, so only choose its picture.
   - Do not repeat a story @wealth or another big page ran in the last week unless the angle is clearly different.
5. Choose dramatic pictures. The program relights them, adds glow, smoke, film grain and gold foil, and rejects soft photos.
   - `{"person": "Full Name", "mood": "red"}`: large portrait. Moods: fire, ice, gold, red, teal, violet.
   - Cover: `{"person": "...", "panels": [place, place, place]}` puts the person in front of 2 to 3 worlds from the story.
   - Best cover: three looks of one star. `{"person": "A", "with": "PHOTO_ID", "panels": [{"person": "A", "with": "ID2"}, {"person": "A", "with": "ID3"}]}`.
     Put names in `lookup.txt` and push; the "Look up photos" run lists every licensed photo with its ID, date and title,
     and saves contact sheets in `out/lookup/`. Look at them and pick flattering, powerful shots: no odd expressions.
     A line like `Zendaya | Paris` narrows the search.
     Pick premieres and fan events of the movie in the story, where stars dress for the part.
   - `"face": 0.17` on a photo pulls back to show the whole outfit (default 0.36 is a close-up).
   - Every picture should give awe or thrill: big faces, eyes to camera, night, fire, storms, huge places. No dull snapshots.
   - `{"people": ["A", "B"]}`: 2 to 4 faces side by side. `"insets": [..]` adds one or two round pictures to a portrait.
   - `{"person": "A", "hidden": true}` is a silhouette; the next slide uses `{"person": "A", "same": true}` to reveal them.
   - `{"thing": "Wadi Rum", "with": "sunset", "backup": "Sahara", "mood": "fire"}`: a real place. Always give a backup.
     Prefer striking, specific places at night or sunset, without big advertising screens.
   - `{"file": "images/DATE/x.jpg", "ai": true}`: scene made in Magnific. `ai` is false for Magnific stock photos.
   Movies: use the actors plus places or Magnific scenes that suggest the story. No film stills, posters, costumes,
   studio characters or logos. Never generate a real person or change someone's face or body.
   Use at most 6 people per post, so the credits fit in the caption.
6. Caption under 900 characters: second hook, short story with exact numbers, a question. Up to 5 hashtags.
7. Save `posts/YYYY-MM-DD-am.json` or `-pm.json` in the shape of `examples/sample.json`, then push.
   Set `"sponsored": true` on paid posts. The program will then refuse celebrity photos.
8. Next run, read `out/*/result.json`. Report skipped posts and replace them if the slot is still open.
