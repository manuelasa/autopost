# Brief for each scheduled run

Morning run fills 09:30, 12:30 and 15:30. Afternoon run fills 18:30 and 21:30.

1. Search the last 24 hours of entertainment, business and tech news, plus what is trending.
   List about 20 stories. Aim for roughly half entertainment, a quarter business, a quarter tech and culture.
2. Keep the stories most people would send to a friend. Drop anything used in the last 60 days (see `posts/`).
   Take ideas from the news, never slides, captions or images from another page.
3. Confirm each number, name and date with two independent sources. If they disagree, drop the story.
   No rumours, health claims, deaths under dispute, or claims about someone's private life.
4. Write 7 to 10 slides. Slide 1 is the hook, one fact per slide, last slide is the follow line.
   The program fills in the last line itself from `closers` in `config.json`, so only choose its picture.
   Cover 4 to 12 words, other slides under 14 words.
5. Choose a picture for each slide:
   - `{"person": "Full Name"}`: a real celebrity. The program finds a licensed photo and writes the credit.
   - `{"thing": "Apple Park"}`: a real place or object, found the same way. Add `"backup": "New York City"` with a second, easier place.
     Prefer specific, striking subjects ("Cape Sounion", not "Greece").
   - `{"file": "images/DATE/x.jpg", "ai": true}`: scene made in Magnific. `ai` is false for Magnific stock photos.
   Movies: use the actors with `person`, plus Magnific scenes that suggest the story without showing the character.
   Never generate a real person, a studio character, a logo or a film still in Magnific.
   Use at most 4 `person` slides per post, so the credits fit in the caption.
6. Caption under 900 characters: second hook, short story with exact numbers, a question. Up to 5 hashtags.
7. Save `posts/YYYY-MM-DD-am.json` or `-pm.json` in the shape of `examples/sample.json`, then push.
   Set `"sponsored": true` on paid posts. The program will then refuse celebrity photos.
8. Next run, read `out/*/result.json`. Report skipped posts and replace them if the slot is still open.
