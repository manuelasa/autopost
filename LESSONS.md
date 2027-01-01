# What we have learned (keep under 40 lines; newest first)

- 2027-01-01: If the face drifts out of view in one cut (dark stage, moving camera), give `focus` as a list with null for the other cuts, like [null, null, null, 0.58]. Check frames every 2 seconds. This kept James Earl Jones in view when `shift` could not.
- 2027-01-01: A stray "-" from the speaker before can start the first caption. `"fix": {"-": ""}` removes it.
- 2027-01-01: Start on the answer, not the question, and let the first story line say what the question was about ("Steve Jobs and Bill Gates never finished college").
- 2027-01-01: Carousels: for a star who shares a name with places (Muhammad Ali finds the Cairo mosque), put the exact photo title in `person` ("Muhammad Ali 1966"). A cover with one big face in front of two places beat three looks in the same jacket.
- 2027-01-01: Vertical World Economic Forum clips have a blue frame and their own subtitles. Add `"box": [x, y, width, height]` (source pixels) to keep only the footage inside ([252, 408, 700, 900] worked for Sam Altman). Fix jumbled transcript words by cutting around them.
- 2027-01-01: If a chosen photo fails (no face found), the program quietly takes the next one, even a statue or a movie monster. Compare the photo IDs in the log with your choice.
- 2027-01-01: A `fix` applies to that word everywhere in the Reel, so check it is not used twice. To add a missing word, put it in the next word's fix ("every": "An every").
- 2027-01-01: Use a story line for a surprising fact about something the speaker mentions (the Cast Away volleyball sold for over $300,000), not for its name or date.
- 2026-12-31: When two people matter, `shift` +0.2 to +0.35 brings the second one in. After a jump cut the program may lock on the other face, so look at every cut and give the last one its own number (-0.35 kept both Fidias and Musk in view).
- 2026-12-31: Parts of creator videos shown inside a phone frame have their own burned-in words, which double our captions. Choose another part.
- 2026-12-31: Open on the famous face, not on the interviewer asking the question. Cut straight to the star's first strong line.
- 2026-12-31: Press interviews have a film title sign beside the star. If letters show at the edge, `shift` 0.1 hides them.
- 2026-12-31: If a cut ends without a full stop, the next speaker's words join the same caption. Add one with `fix`, for example "double": "double.".
- 2026-12-31: A cut that ends right on a word boundary lets the next word leak into the captions ("It But it will be done"). End the cut about 0.2 seconds earlier, and read the caption list in result.json.
- 2026-12-31: If the speaker sits at the edge in one cut only, give `shift` as a list, one number per cut (+0.22 moved Kennedy back to the middle). A 640x480 tape still looks good when the face is close.
- 2026-12-31: Emmanuel loves real voices and famous faces (Obama on Michael Jordan). He finds animated photos without a voice boring.
- 2026-12-31: Bright subjects (fireworks) came out blown out on the first cover. The program now protects highlights; still check.
- 2026-12-31: He wants plain, clear, exciting words. "Zendaya disappeared into 4 movies" was called vague.
