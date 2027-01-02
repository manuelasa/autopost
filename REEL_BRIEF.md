# Brief for Reel runs

Five Reels a day, each halfway between two carousels: 03:09, 07:57, 12:45, 17:33, 22:21 New York time.
A Reel is a real clip of a real person speaking, with our own storyline on top. It can be from any year. Focus: business, celebrity, tech.

## 1. Pick the moment
- Read `LESSONS.md`, `out/stats.json` and the last 15 files in `reels/`. Not the same person twice in a row, not the same clip moment ever, and at most 2 Reels a day from one event.
- Read `WHAT_WORKS.md`, then run `python3 learn.py next YYYY-MM-DD HH:MM` with this slot. It says REPEAT WHAT WORKS (7 slots in 10) or TRY SOMETHING NEW (3 in 10).
  Choose a moment that fits, among those that pass every check here. It never overrides the source, fact or safety rules. Do not ask Emmanuel to review results.
  Every file needs `"labels": {"topic": "...", "style": "...", "hook": "..."}` with the words listed at the top of `learn.py`. Label honestly: the page learns from it.
  Also write `"send_to": "..."`: the one kind of person you would send this to and why ("a friend who never gives up"). Sends reach strangers most.
  If no real person comes to mind, the story is not good enough: choose another. "Everyone" is refused.
  Once the page has about 200 followers, Reels in TRY SOMETHING NEW slots go out as trial Reels by themselves. Nothing to do.
- Easy rule from Emmanuel: if it went viral 10 years ago, it can go viral again. Look for a funny reply, a goosebump line, a prediction that came true, a famous person before they were famous, a legend remembered, an unbelievable admission.
- Test: would you send this to a friend, or save it? Does it hook in the first 2 seconds? Is there a payoff at the end? Two yes and a payoff, or choose another.
- Fresh official clips of popular news are welcome (White House, Senate, NASA). Politics stays neutral: no campaigning, no mocking a side, no more than one political figure Reel a day unless the moment is about business, celebrity or tech.
- Never: tragedy as thrill, private-life or unproven accusations, health claims, cruelty, slurs or strong swearing, minors, anything sexual or violent.

## 1b. The series: "They said it years ago. Then it happened."
Agreed with Emmanuel on Jan 1, 2027. When `learn.py next` prints SERIES REEL, this slot belongs to the series (2 of 5 Reels a day, moving slots).
- A famous person makes a clear claim on camera, and we show what really happened. Predictions that failed badly count too, and are just as fun. Never mock the person.
- 15 to 25 seconds. First cut: the claim itself, in the first 2 seconds. `head` holds the year and the claim ("2010: Elon Musk says / he will reuse a rocket").
- Story lines: why it sounded crazy then, then what happened, with an exact date or number. The last line is the payoff. Two sources for the outcome.
- The claim must be real and complete. Never cut a maybe into a promise, and never call something a prediction if it had already happened.
- Add `"series": "said-it"` to the file, so the check can compare the series with the other Reels. Use `"style": "prediction"`.
- If no clip passes every check in time, post a normal Reel without the `series` line. Never stretch a weak clip to fit.
- Good starts: the Kennedy Moon Reel in the reserve, old interviews and speeches of founders, NASA and World Economic Forum clips. Save every find in section 5 with the word SERIES.

## 2. Where clips come from (the program refuses the rest)
- `commons:PAGE_ID` with a licence that allows reuse and editing, and `nasa:NASA_ID`. Never film, TV, music video, sports broadcast, concert or news agency footage, even if someone tagged it free. Avoid clips where music is playing, or copyrighted songs or film scenes are shown.
- Judge the uploader too: official government, NASA, World Economic Forum, Voice of America (own footage) or the creator's own channel are fine. A random account with a famous show is not.
- Search: put one query per line in `videos.txt` (`deepcat:"Videos of Bill Gates"` lists a person's videos), then `bash tools/send.sh "search" videos`, read `out/lookup/videos.json`.
- Words: put `commons:ID` in `speech.txt` (or `commons:ID@600-2400` for part of a long one), `bash tools/send.sh "listen" speech`, read `out/speech/`. Transcripts already made are listed there: use them first, it saves time.
- Best quality first: 1080p, then 720p. The program refuses under 460 lines. Old tapes are fine if the face is clear.

## 3. Write the file `reels/YYYY-MM-DD-HHMM.json` (copy the shape of `reels/2026-12-31-1245.json`)
- `cut`: 1 to 6 parts, `[start, end]` in the clip's seconds, 15 to 60 seconds in all. Start exactly on the first word of the hook, end just after the payoff and leave about 2 seconds of reaction. Never cut so that a person seems to say something they did not mean, and never join a question to a different answer.
- `head`: two short lines, 3 to 11 words, names the person and the surprise. `story`: 3 or more lines of our own, one every 2 to 18 seconds of the Reel, each adding context, a fact or a payoff that the clip does not say (what year it is, what happened next, who is watching). Never just describe the picture or repeat the speech.
  This storyline is what makes it original for Instagram. A Reel with only subtitles counts as a repost and stops being recommended.
- `fix`: correct misheard words (listen for names, numbers). Captions must match what is said. `gold`: up to 3 phrases to light up.
- `focus` (0 to 1) or `shift` moves the view sideways when a second person matters. `box` [x, y, width, height] in source pixels crops away a designed frame around the footage; keep it 460 lines or taller.
- `caption`: 120 to 900 characters. First line names the person and the surprise. Then the story with exact facts, year and place, then one real question. 3 to 5 specific hashtags.
- `sources`: two or more pages that support every fact in the story lines and caption. `goals`: love, watch, share, save, engage, repost or follow. `why`: one honest sentence.
- `hold` (up to 2): seconds to keep the last frame, when the source fades to a title card right after the last word.
- No black bars, no borders, no other page's watermark. The program fills the screen by itself.

## 4. Look, then post
- `bash tools/send.sh "preview" reel` makes a preview only. View `out/reels/NAME/sheet.jpg` and a few full frames of `preview.mp4` (ffmpeg). Check: face in view, headline readable, captions correct, nothing important covered, no title cards or black frames, strong last second.
- Fix until it is great. Then add `"ok": true` and send again. `result.json` must show a `buffer_id`.
- A Reel goes out in every slot, always. If a clip fails, take the next one on the list below, or a file from `reserve/reels/`.

## The reserve
`reserve/reels/` and `reserve/posts/` hold finished posts without `ok`. The safety net posts the oldest one if a slot is still empty 25 minutes after its time.
Keep at least 3 of each. To add one: preview it in `reels/` or `posts/` (any future date and slot), then move the file into the reserve and delete its preview folder in `out/`.
For a carousel, run `python safety.py store posts/NAME.json` instead: it keeps the exact slides you looked at, so the same ones are posted.
Reserve carousels are always `"kind": "fact"`, so they never go out of date.

## 5. Clips already found (tick off by using them; add new finds here)
- commons:53867594 White House 2016 Medal of Freedom: Obama on Bill Gates, Tom Hanks, Ellen DeGeneres, Robert De Niro, Diana Ross, Bruce Springsteen, Robert Redford (Jordan and Tom Hanks are used; best still open: Kareem and the year college basketball banned the dunk, 1411 to 1457; Bill Gates and his first date line, 86 to 116; De Niro and his mobsters, 607 to 644; Springsteen "I am the President, he is the boss", 1854. Leave this event alone for a few days)
- commons:55139027 Obama behind the scenes with Team USA basketball 2012, 1080p (some swearing early on: avoid it)
- commons:188895168 Elon Musk at Davos, January 2026 (aliens and Mars are in the reserve; still open: AI smarter than any human, robots outnumbering people, optimism at the end)
- commons:189379059 Elon Musk on optimism, 28 seconds, vertical 1080p
- commons:178708298 Obama and Musk at SpaceX 2010 (car and reusable rocket are used; still open: escape system, "land on a truck")
- commons:204531764 Obama at the 2015 White House Correspondents dinner: jokes, and the anger translator with Keegan-Michael Key (choose light jokes, not attacks on one party)
- commons:44049510 White House astronomy night, commons:54359212 Obama and astronaut Scott Kelly
- commons:81667466 President Kennedy, Rice University 1962 (transcript ready; the Moon promise at 542 to 561, 933 to 944 and 1016 to 1033 is in the reserve; still open: 50,000 years of history squeezed into 50, at 124 to 214)
- commons:198093447 Lin-Manuel Miranda freestyles in the Rose Garden, 1080p
- commons:154970015 Rebecca Ferguson on Mission: Impossible (pregnant fights and the 2 month break, 104 to 113 and 191 to 214, are used)
- commons:149704615 Sam Altman at Davos 2024 (chess, 7 to 35, is used; still open: he looks up the author after a good book, 35 to 47. Needs `"box": [252, 408, 700, 900]`)
- commons:154051698 Jensen Huang on India (transcript ready; dry, only if nothing better)
- nasa:James_Doohan_at_GSFC_1992 James Doohan (Scotty) at NASA (how he picked the accent, 1358 to 1390, and engineers thanking him, 2360 to 2372, are used; his own D-Day story at 394 to 482 shows only a far stage and the audience, no close face; still open: Scotty in other accents, 1412 to 1532, but avoid the ethnic jokes)
- commons:204258996 Nvidia CEO in the Senate, December 2026: avoid the personal affair questions, that is private life
- commons:188897587 Fidias hugs Elon Musk, 4K: the meeting, the 5 percent chance and the hug are used. Fidias is now a serving member of the European Parliament and party leader, so state that as a plain fact, never praise his politics, and do not use him again soon
- commons:189379671 Fidias hugs 100 celebrities (his own channel, free licence; same caution)
- commons:66465940 Steve Wozniak interview, Perth, August 2016, 1080p, made by The Conversation (transcript ready; the fake name at college, 52 to 92, is used; still open: he was terrified of a huge computer bill and ran from Colorado, 136 to 168; the Apple II and the first color games, 291 to 340; "kids with computers would put us adults out of business", 438 to 444)
- commons:54439646 James Earl Jones performs Othello at the White House, 2009 (in the reserve with his childhood stutter story; do not use again)
- NASA: Apollo 11 and Apollo 13 crews and mission control, James Doohan (Scotty) at NASA 1992, Eddie Vedder calls the space station
- commons:54153792 Oprah Winfrey after her Medal of Freedom, White House 2013, 720p close face all the way (pretending to be Barbara Walters, 155 to 177, is used; still open: "every person who is born has a calling", 108 to 133, and hanging up on the President's call in shock, 12 to 31)
- commons:74448553 Stephen Hawking at UC Berkeley, 2007, 720x480 (transcript ready from 500 to 2700). Great lines, but the camera mostly shows slides. His face is in view at about 1645 to 1652. Before the Big Bang joke (1495 to 1510) has no face. Still unchecked: pizza and microwaves, 2366 to 2408. The Pope story at 2483 to 2541 is disputed by Catholic writers, so leave it out
- commons:153641408 Stan Lee on what makes a superhero, 24 seconds: NOT used, it is taken from a documentary film (Life After Flash), and we never use film footage
- commons:51905721 Stephen Hawking meets President Clinton at the White House, 654x480 (not listened to yet)

- nasa:NHQ_2019_0916_Brad Pitt Speaks with NASA Astronaut Nick Hague on the Space Station about Artemis Program (720p, transcript ready; "let's talk about me", 51 to 66, and Clooney or Pitt, 972 to 990, are used; still open: "who controls the jam box?" and the bad dad jokes, 655 to 706; calluses on top of his feet, 733 to 762)
- commons:53698264 Virginia McLaurin, 106, meets and dances with the Obamas, White House, February 2016, 89 seconds, 1080p. Went viral 10 years ago, an ordinary person meeting famous ones: strong candidate. NOT previewed yet: check for music under the dancing, and correct the transcript by hand ("I thought I would never live to get in the White House", "I'm here to celebrate Black history"). Say "106 by her own count", her age was never officially proven. Facts: obamawhitehouse.archives.gov/blog/2016/02/22 and npr.org/2022/11/16/1137082042
- commons:54289990 The Obamas surprise visitors on White House tours, 2013, 132 seconds, 1080p (not listened to yet)
- commons:198089184 Obama speaks before the Hamilton cast performs, White House, March 14, 2016, 720p (transcript of 0 to 1100 ready; "we all started laughing, who's laughing now", 605 to 652, is used. After the speech it is the show itself: copyrighted songs, never use)
- commons:198089308 Lin-Manuel Miranda interviews Obama, March 14, 2016, 1080p, very close face, transcript ready. Tells the SAME Hamilton story ("good luck with that", 116 to 140), so not soon. Still open: why decisions are never 100 percent sure, 745 to 792
- commons:54224343 Tim Berners-Lee, World Economic Forum 2016, 1080p, transcript ready. SERIES candidate: 10 years ago he said what the web would be like "in 10 years' time", 123 to 145. Not previewed: check for music and burned-in words
- commons:109752088 Apollo 11 crew press conference before launch, 1969, 655x480, transcript ready, not read yet. Possible SERIES
