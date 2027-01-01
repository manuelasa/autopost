# Brief for each scheduled run

The day is split into 5 equal blocks of 4 hours 48 minutes, New York time. One run starts as each block ends,
picks ONE story from the last 24 hours, the newest exciting one first, and posts it about 45 minutes later.
(Until Jan 1, 2027 a story had to break inside its own block. Emmanuel widened it because too few posts were recent news.)

| Block | Run starts (`block_end`) | `slot` |
|---|---|---|
| 00:00 to 04:48 | 04:48 | 05:33 |
| 04:48 to 09:36 | 09:36 | 10:21 |
| 09:36 to 14:24 | 14:24 | 15:09 |
| 14:24 to 19:12 | 19:12 | 19:57 |
| 19:12 to 00:00 | 00:00 | 00:45 (dated the new day) |

0. **Give the audience what it wants.** Read `WHAT_WORKS.md`, then run `python3 learn.py next YYYY-MM-DD HH:MM` with this slot.
   It says REPEAT WHAT WORKS (7 slots in 10) or TRY SOMETHING NEW (3 in 10). Among the stories that pass every check below, choose the one that fits.
   It never overrides the time, fact, photo or excitement checks, and a big story that just broke beats it. Do not ask Emmanuel to review results.
   Every post file needs `"labels": {"topic": "...", "style": "...", "hook": "..."}` next to `slot`, with the words listed at the top of `learn.py`. Label honestly: the page learns from it.
   Also write `"send_to": "..."`: the one kind of person you would send this to and why ("a friend who never gives up"). Sends reach strangers most.
   If no real person comes to mind, the story is not good enough: choose another. "Everyone" is refused.
1. Search widely for what broke in the last 24 hours, starting with this block: entertainment, celebrities, sport, business, tech, science, culture, records,
   strange but true. Overnight, look at Asia, Europe, Australia and Africa too. At most 25 web calls a run.
   Never open Instagram, @wealth or similar pages.
   Style of story: famous names, huge or odd numbers, first-ever events, luxury, comebacks, "wait, what?" facts.
2. Check the time, not just the date. Find when the news was FIRST reported (publish time on the article, wire time stamp or official post),
   convert it to New York time and open at least two reports. An article published now about older news is old: use the earliest report.
   Search pages can be stored copies, so check the retrieval date. If the time cannot be confirmed, drop the story.
   A follow-up to a bigger story counts when the new development itself happened in the last 24 hours and is the headline of the post.
   If two stories are equally exciting, take the newer one. Never write "just" or "today" about something from yesterday.
   Put it in the file: `"broke_at": "2026-12-31T18:40:00-05:00"`, `"block_end": "2026-12-31T19:12:00-05:00"` and two or more `sources`.
   The program refuses anything more than 24 hours older than `block_end`. Never change a time to get past it.
   **A post goes out in every block, always (Emmanuel, Dec 31).** If no news passes, do one of these instead, never old news dressed up as new.
   Limits per day: 1 fact and 2 roundups, and the program enforces them. News comes first, then a roundup; save the fact for when a roundup would be weak.
   Only when 2 roundups are used may a second fact fill an empty block:
   - `"kind": "fact"`: an amazing true fact in business, celebrity or tech (science and history work if people would gasp). No `broke_at`.
     Examples: how one $20 decision built a company, what a star was paid for a tiny role, an animal or machine that seems impossible.
     Two strong sources that support the headline exactly. Doubtful "scientists found" headlines fail: check the study, and do not overstate it.
   - `"kind": "roundup"`: "What just happened in the last 24 hours": 6 to 8 real stories, one slide each, from the last 24 hours. Four or more sources, plus `block_end`.
     Good for quiet nights. Put 3 famous faces from the stories on the cover. At most two roundups a day, with no story repeated between them or from our own posts.
3. Vary the stories: read today's and yesterday's files in `posts/`. Not the same person, company or event within 7 days (one real follow-up is allowed), and not the same
   category twice in a row. Pick what most people would send to a friend.
   Confirm each number, name and date with two independent sources. If they disagree, drop the story and take the next one.
   No rumours, unproven accusations, health claims or private-life claims about anyone, and no tragedy used as a thrill.
   **The excitement test (Emmanuel's rule).** Line up at least 5 candidates that pass the time check and ask of each:
   "Is this exciting enough, and is it the type of story @wealth would post?" Judge from the style notes here, without opening the page.
   It needs at least 3 of these 5: a name or thing almost everyone knows; a shocking number or a first ever; a strong feeling
   (awe, thrill, disbelief, envy); a reason to send it to a friend; striking pictures we can legally use.
   Pick the highest scorer. If none reaches 3, use a fact or a roundup. Routine news (earnings, minor scores, policy, product updates) fails.
   **Last check before pushing.** Reread every slide as a stranger: true, clear, exciting, fair to the people named, inside the 24 hours,
   and every picture sharp and flattering. If any answer is no, fix it or change to a safer fact. Never send a doubtful claim, and never leave the block empty.
4. Write 8 to 10 slides that make people need the next one.
   - **The twist (Emmanuel's rule, Jan 1, 2027).** Bigger pages may post the same story first, so ours must hold something theirs does not.
     Every carousel has one true, surprising detail that changes how the reader sees the story. Look for it in the long reports, interviews,
     records and older articles, not in the headlines. Pick the strongest of these six:
     `money-trail` who really got paid, or lost out; `before` what happened years earlier that makes today ironic;
     `hidden-link` a surprising connection between two things people know; `scale` the big number turned into something you can picture;
     `what-next` the dated thing that happens because of this; `overlooked-person` the person behind it whom nobody mentions.
     Test it: if the detail is in the headline or first lines of the big reports you opened, it is not a twist. Find another.
     Tease it on slide 1 or 2 with a direct question or a clear hint, and reveal it in the second half so people swipe to it.
     It needs the same proof as any fact: two sources. If there is no true twist, choose another story. Never stretch or invent one.
     Put it in the file: `"twist": {"type": "before", "text": "the detail in one sentence", "slide": 7, "source": "LINK"}`. The link must also be in `sources`.
     `guide.py` refuses a carousel without it. In a roundup, the twist belongs to one of the stories.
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
6. Caption and reach (checked Dec 31, 2026 against what Instagram says; the main signals are watch time, sends and likes).
   - Under 900 characters. The first line shows before "more": name the person or thing people would search for, plus the surprise.
     Then the short story with exact numbers in natural words people type into search, then one real question that is easy to answer.
   - Sends reach new people most: pick stories that make someone think "my friend has to see this". Keep them swiping: every slide earns the next.
   - 3 to 5 hashtags, never more than 5, all specific to the story: the person, the title or team, the topic (#Zendaya #TheOdyssey #BoxOffice).
     Hashtags help search, they do not add reach. Never #fyp, #viral, #explore, unrelated trends or a copied set used on every post.
   - Everything original: our own words and design. Pages that mostly repost others lose recommendations, photos and carousels included.
   - No "like and tag 3 friends to win" bait, no fake urgency, no misleading cover.
   - `python3 guide.py posts/FILE.json` checks length, hashtags, questions and bait. `tools/send.sh` and the program refuse a post that fails.
     Passing it is the minimum. You still judge the hook, the pictures and whether people would send it.
7. Save `posts/YYYY-MM-DD-HHMM.json` (date and time of the slot) in the shape of `examples/zendaya.json`, which shows the agreed look,
   with one post plus `broke_at` and `block_end`. Set `"sponsored": true` on paid posts; the program then refuses celebrity photos.
   Before pushing it, choose photos: put names in `lookup.txt`, run `bash tools/send.sh "photo ideas" lookup`, view `out/lookup/`.
   Then `bash tools/send.sh "story" post`. It pushes, waits, and prints the photo log and the result.
8. Look before you post. The first push makes a preview only. View every slide in `out/`: sharp, bright faces, nothing blown out, blurry, cropped or unflattering.
   Fix and push again until it is great. Then add `"ok": true` next to `slot` and push once more: that queues it in Buffer.
   `out/*/result.json` shows `buffer_id` when it was queued. If a post is refused, fix it and push again. Do not queue a story twice.
9. Focus: business, celebrity, tech. Each post must make people do at least one of these: love it, swipe to the end, send it to family or friends,
   save it, comment, repost, or follow. Write in `"why"` which one and why. Read `LESSONS.md` before choosing.

## Same name, wrong person
Two famous people can share a name (Jon Favreau the film director and Jon Favreau the Obama speechwriter). The photo search only matches names.
For every person, read the photo title and description and make sure it is the right one (job, event, place). If it is not certain, use a place or object instead.

To store a previewed fact carousel in the reserve: `python safety.py store posts/NAME.json`, then commit and push.
