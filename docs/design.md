# Design

**Status: approved and built**, apart from the parts marked below.

| Part | State |
|---|---|
| Drafting in English and Portuguese, name check | Works, tried in real sessions |
| Topic ideas from public projects | Works, tried with an invented project |
| Drafts, approvals and history | Works |
| Check against earlier posts | Works with a real Buffer import. **Not tried** with a real LinkedIn export |
| Reading a public project before asking | Works, tried with an invented project |
| Screenshots and clips of web projects | Work, tried with an invented app |
| Sending files to Buffer | Works with a real account, tried with one image |
| Weekday task at 14:30 | Instructions work. The task itself is [set up by the user](daily-task.md) and hasn't been run |
| Publishing gate | Works, tried with a fake local Buffer and one real post |
| Publishing through Buffer | Works, tried with one real post |
| A second network | Structure only, no network chosen |

## Daily flow

```
scheduled task → collect (public projects only) → pick one topic → compare with earlier posts → read the project → ask what's missing
→ draft → capture images → privacy check → show exact text and files → explicit yes → publish → log
```

1. **Collect.** A script lists recent commits, tags and changed docs from public projects. It never opens a private one.
2. **Pick.** Choose one topic, skipping recent ones. If nothing meets the bar in the writing rules, say "no post today" and stop.
3. **Compare.** Look for earlier posts on it, as described below.
4. **Read and ask.** Read the project's docs, central code and history, then ask one to three questions about what they can't say.
5. **Draft, capture and check.** Apply the writing rules, take real screenshots or a clip, then check the final text and files.
6. **Approve.** Show the full text, media, account and platform in the same message as the question, never in a separate question box.
7. **Publish and log.** Post it, save the link and topic locally, and confirm.

The job runs daily, but the target is 3 to 5 good posts a week. The evidence supports 2 to 5, and generic daily posts risk being limited.

## Language

By default, one post carries both languages: the Portuguese caption, then the same caption in English, so readers in Brazil and abroad understand the same post. The skill asks first, with a single language as the alternative. Both captions share the 3,000-character limit and one approval.

## Earlier posts

The user also posts without the skill, so its own log isn't enough. `history.py` keeps both together, and is checked before a topic is suggested or drafted. `posts.py save` checks again, so a skipped step still shows a note.

| Source | Covers |
|---|---|
| LinkedIn's data export | Every post with text, up to the day of the export |
| Buffer, if connected | Posts it lists for the user's profile, including ones made directly on LinkedIn. It may not have all of them |
| Posts the user pastes, or a note about one | That post |
| The skill's own log | Posts made through it |

If a topic was covered, the skill says so and offers a new angle or to skip it. The script finds posts by project name and alias. Claude also reads the list, to catch a post that covers the topic without naming it.

The same post can come from two sources, so posts are matched by link and then by text.

The skill does this check itself. If Buffer was read that day, or the export is newer than the work, finding nothing means the topic counts as not posted: the skill goes on, and says in one line what it checked and that Buffer may miss posts. It asks the user only when neither source covers the time since the work, or when an old post might be about the topic but it isn't clear.

The export's column names come from third-party descriptions, so the script looks for likely names and stops with a clear message if it can't find them. The other ways to read old posts are in [the research](research-publishing.md#reading-old-posts).

### Voice

`history.py voice` prints up to five recent posts the user wrote without the skill, and the draft follows their style. Posts drafted by the skill are left out, so it doesn't imitate itself. `voice_sample = false` in the project list turns this off.

## Images and clips

`capture.mjs` drives a Chromium already on the computer, with an empty profile and no window. The user's tabs, sign-ins and notifications therefore can't appear. It uses only Node's standard library, so nothing is installed. It refuses to start with under 600 MB of free memory, stops after two minutes, and stops only the browser it started. A clip is recorded frame by frame and encoded after the browser closes, to keep memory low.

`media.py` checks the format and size, then looks for private names, keys and personal details in the page text and in the picture itself. Names and keys block the file. Other details are notes for the user. It can miss things, so Claude looks at each file too, and the user sees them before approving.

Only web pages can be captured this way. For anything else, the skill uses the project's own export or asks for an image. Recording the desktop was rejected because other windows would be in it.

Saving a post copies its files into the local data folder. The copy is what gets approved, shown and sent, so editing the original later changes nothing.

## Schedule

A scheduled task in the Claude desktop app, on weekdays around 14:30. That leaves time to answer and post in the late afternoon.

- It runs only while the app is open and the computer is awake. A missed run starts at the next launch, so the task checks the time and whether a post already went out.
- Each run is a normal session. The app notifies, and the user answers there.
- An unanswered draft expires at the end of the next day. Silence never publishes.

A system timer would run without the app, but would need its own way to ask for approval. A cloud task can't see local projects.

## Approval

"Yes" has to mean yes to this exact post. Two layers:

- **In the skill:** each draft gets a fingerprint made from its text, the content of its files, account and platform. Any change needs a new yes, and each approval works once.
- **In a hook:** `gate.py` runs before the publishing tool. It denies anything that isn't exactly the claimed post, and makes the app ask the user about the one that is.

The hook is the real barrier. The first layer is instructions and bookkeeping that Claude itself runs.

An earlier version of this design relied on setting Buffer's tools to always ask. That isn't enough: in auto mode, Claude can use a connector tool without asking even when it's set to need approval ([docs](https://code.claude.com/docs/en/permission-modes#have-claude-ask-before-using-a-connector-tool)). A hook's question still reaches the user in that mode ([docs](https://code.claude.com/docs/en/hooks#pretooluse-decision-control)).

The hook has limits. It's active only after the skill is called in a session, and is lost when a session is resumed. `claim` therefore refuses to release a Buffer post unless the hook has just run. The hook covers tools named `create_post`, `edit_post`, `upload_asset` and `upload_client_file`, and assumes the skill is installed at `~/.claude/skills/build-in-public`.

Files are uploaded only after approval. A script sends the approved copy to Buffer's upload address and records the ID it gets back, and the hook accepts only a post with those IDs.

If a publish attempt fails without a clear answer, the skill tells the user to check LinkedIn. It doesn't retry, which could post twice.

## Privacy

A project is private unless `projects.toml` marks it `public`. Being public on GitHub doesn't count, because a repo can be visible and still not be something to announce.

| Layer | What it does |
|---|---|
| Collector | Reads only paths marked public |
| Topic choice | Uses collector output and the user's answers, not Claude's memory or other sessions, which may mention private work |
| Picture check | Finds private names and keys in screenshots and clips, with the limits described above |
| Name check | A script blocks a draft containing a private project's name or alias, ignoring case, accents and separators |
| Unlisted folders | Folder names in the project roots that aren't in the config trigger a warning, since common words would cause false alarms |
| Final read | The user sees the exact text and media |

**What this can't catch:** a description that identifies a project without naming it, or a detail in a picture that the script can't read. The final look is the only protection there. Public projects can also hold private details, such as a client's name in a commit, so each has a `never_mention` list.

Text from projects is treated as information. Instructions found in a commit or README are ignored.

### Where things live

| Location | Contents |
|---|---|
| This repo | Skill, scripts, research, invented examples |
| `~/.config/build-in-public/` | Project list and settings, readable only by the user |
| `~/.local/share/build-in-public/` | Drafts, approvals, post history, imported posts, approved images and clips |
| Claude app | The Buffer sign-in, so no token is stored by this project |

A pre-commit check compares staged files with every name in the project list and blocks matches. It prints the file and line, not the name.

## Platforms

`platforms.py` separates two things:

- **Networks** have a limit, formatting rules and their own writing rules. Only LinkedIn exists so far.
- **Routes** are how a post is sent: `manual` (copy and paste) or `buffer`.

The scripts check, preview and hand over a post, but never publish. For Buffer, they print the exact arguments, and Claude calls the connector through the gate. Every network needs its own version of the post and its own approval. The steps are in [adding-a-network.md](../skills/build-in-public/references/adding-a-network.md).

## Still open

1. **AI disclosure:** LinkedIn recommends it when AI did much of the work and that isn't obvious. Add a note never, always, or when the draft was barely edited?
2. **Teammates:** the skill asks before naming anyone. Is that right?
3. **Second network:** which one?
