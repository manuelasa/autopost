# Autopost

Claude writes the stories. This program finds licensed photos, adds credits, makes the slides and queues them in Buffer.

## Set up once
1. Create a **public** GitHub repository and put these files in it. Buffer loads slides from there, so slides are visible to anyone.
2. In the repository: Settings > Secrets and variables > Actions. Add `BUFFER_API_KEY`. The Buffer channel ID is in `config.json`.
3. In `config.json` set the page name, colours and a contact email or page address (the photo library asks for one; it is public).
4. Leave `publish` as `false` for the first test. Slides appear in `out/`. Set it to `true` to go live.

## Photo rules built in
- Only CC BY, CC BY-SA, CC0 and public domain. Non-commercial and no-editing licences are rejected.
- The file name must name the person, and a face must be found.
- Credit, licence link, source link and "cropped and text added" go in the caption, with a short credit on the slide.
- Sponsored posts can't use celebrity photos.
- If no suitable photo exists, the post is skipped instead of guessed.

A face check can't confirm *whose* face it is, so group photos can still pick the wrong person.
