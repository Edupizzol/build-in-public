# Screenshots and clips

Show the real thing working. Never build an imitation screen, edit a result into a picture, or generate an illustration. If you can't capture it, say why and ask the user for an image.

Commands use `${CLAUDE_SKILL_DIR}` for the folder that holds SKILL.md. Keep every file outside any repo, in a new temporary folder.

## 1. Get it running

Only for a project marked public, or one the user pointed to.

1. **Look for a public demo** named in its README. Opening it is the lightest option. Don't sign up, sign in or send forms with personal data. Check that it isn't showing other people's data.
2. **Otherwise run it locally**, following its README. Read the start command before running it. Use its demo, mock or sample data. Don't start anything that deploys, sends messages, spends money, or changes a real database.
3. **Don't install anything without asking**, including the project's own dependencies. Say what would be installed and roughly how big it is.
4. **Check memory first** with `free -m`. The laptop has 8 GB. Start one thing at a time, avoid Docker stacks and local AI models, and if under about 1 GB is available, ask the user to close something.
5. Start a server in the background and keep its task or process ID. Afterwards, stop exactly that one. If the port is already in use, something of the user's is running: use another port, and never stop theirs.

If a mock or replay mode is what's on screen, the post and the note to the user must not present it as live.

## 2. Capture

Pick the one to three screens that prove the point of the post, usually the result rather than the home page. Write the steps to a JSON file and run:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/capture.mjs" http://localhost:8000 --out FOLDER --steps steps.json
```

```json
[{"waitFor": "#results"}, {"clickText": "Run"}, {"wait": 2000}, {"shot": "result"}]
```

The start of the script lists every step. It opens its own empty browser with no window, so the user's tabs, sign-ins and notifications can't appear.

**For a clip**, add `--video NAME`. Record when movement is the point: something responding, updating or being solved. Aim for 8 to 25 seconds that start with something already happening. LinkedIn needs at least 3 seconds. There is no sound.

**A recording the project already has** can be used if it shows the current version. Trim it, and convert WebM with `ffmpeg -i in.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart out.mp4`, writing the result to your temporary folder.

**Things that aren't a web page:** use the project's own way to export an image or video, if it has one, such as a game engine's movie mode. Otherwise ask the user to record their screen. Don't record their desktop yourself, because other windows would be in it.

## 3. Look at every file

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/media.py" check FOLDER/result.png
python3 "${CLAUDE_SKILL_DIR}/scripts/media.py" sheet FOLDER/clip.mp4 FOLDER/clip-sheet.png
```

Open each image yourself, and for a clip open the sheet, which shows nine frames. Look for:

- keys, tokens, passwords, emails, phone numbers, real people's names or data
- private project names, other tabs, file paths, internal addresses
- an error message, a half-loaded page, or test text such as "asdf"
- whether it's readable on a phone and shows what the post says

The script catches some of this and misses some, so its "nothing blocking found" isn't enough. Fix a problem by capturing again with other data or another view. Cropping is fine. Don't paint over a result.

## 4. Show them with the draft

Show the images to the user with the file tool if there is one, or link the files. For each, say what it shows, whether the data is real or sample data, and anything the check noted. Suggest which to use: one clip, or one to three images. LinkedIn doesn't take a clip and images together.

Pass the chosen files to `posts.py save` with `--media`. It checks them again and keeps its own copy, which is what gets approved. Another image, a new crop or a new order is a new draft and needs a new yes.

If the user will attach files by hand, offer to copy the approved ones to a folder they can find, such as `~/Downloads`. Delete your temporary folder when the post is settled.
