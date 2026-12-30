# build-in-public

A Claude skill that turns what I'm working on into LinkedIn posts, in English and Portuguese.

**Status: working, with manual posting.** I tell it what the post is about, or ask for ideas, and paste the result into LinkedIn. Publishing through [Buffer](https://buffer.com) is built but hasn't been tested with a real account.

## Use it

Link the skill into Claude's skills folder, from the root of this repo:

```bash
ln -s "$PWD/skills/build-in-public" ~/.claude/skills/build-in-public
```

Then, in a new Claude Code session in any folder:

```
/build-in-public I fixed the bug that made my game's enemies walk through walls
```

| Call | What it does |
|---|---|
| `/build-in-public <topic>` | Drafts a post about that |
| `/build-in-public ideas` | Suggests topics from recent commits in public projects |
| `/build-in-public import my LinkedIn posts` | Explains how to get your old posts from LinkedIn, then imports the file |
| `/build-in-public daily` | What the daily task runs: one topic, or none if nothing is worth posting |

Before suggesting or drafting, it checks what was already posted, including outside the skill. Old posts come from LinkedIn's data export or, if it's connected, Buffer. They also show the skill how I write. If a topic was covered, it says so and offers a new angle or to skip it.

It asks which languages to use, with both as the main option, and whether the project may be mentioned.

To list which projects may appear, copy [the example](config/projects.example.toml) to `~/.config/build-in-public/projects.toml` and edit it there.

It needs Python 3.11 or later and Git. Screenshots also need Chromium or Chrome and Node 22 or later, clips need ffmpeg, and reading text inside pictures needs tesseract. Without them, it asks for an image instead. Run the tests with `python3 -m unittest discover tests`. If you work on this repo, turn on the check that keeps your project names out of commits:

```bash
git config core.hooksPath .githooks
```

## How a post gets out

1. Collect recent work from public projects, or take a topic from me.
2. Compare it with earlier posts, and ask if the history is incomplete.
3. Read the project, then ask only what the files can't say.
4. Draft it with the writing rules. No emojis: a script refuses them.
5. Run the project and take real screenshots, or a short clip, with sample data.
6. Check the text and the pictures for private names, keys and personal details, then show me everything.
7. I paste it, or say yes and it goes through Buffer. A hook compares the text and files with what I approved, and asks me again. Any change needs a new yes.

## Privacy

- A project is private unless it is explicitly marked public.
- Private projects are filtered out before drafting, and the finished draft is checked again.
- The project list, drafts and imported posts stay outside this repo. Only [an example with invented names](config/projects.example.toml) is committed.

## Documents

- [What makes a post work, and what looks AI-written](docs/research-posts.md)
- [Ways to publish to LinkedIn, and the rules on automation](docs/research-publishing.md)
- [Design](docs/design.md)
- [Setting up the daily task](docs/daily-task.md)
- [Writing rules the skill follows](skills/build-in-public/references/writing-rules.md)

## Layout

| Path | What it holds |
|---|---|
| `skills/build-in-public/` | The skill |
| `config/` | Example configuration |
| `tests/` | Tests, with invented projects |
| `docs/` | Research and design |

LinkedIn comes first. Other networks can be added through a small platform layer.
