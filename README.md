# build-in-public

A Claude skill that turns what I'm working on into LinkedIn posts, in English and Portuguese.

**Status: early.** I call it by hand, tell it what the post is about, and paste the result into LinkedIn. It doesn't find topics, run on a schedule or publish.

## Use it

Link the skill into Claude's skills folder, from the root of this repo:

```bash
ln -s "$PWD/skills/build-in-public" ~/.claude/skills/build-in-public
```

Then, in a new Claude Code session in any folder:

```
/build-in-public I fixed the bug that made my game's enemies walk through walls
```

It asks which languages to use, with both as the main option, and whether the project may be mentioned. The name check needs Python 3.11 or later. Its tests run with `python3 -m unittest discover tests`.

## Where it's going

This is the proposal, and most of it isn't built or approved yet:

1. Look at recent activity in the projects marked public.
2. Pick one topic that is worth a post. If there isn't one, say so and stop.
3. Draft the post using the writing rules.
4. Check the draft against the list of private names.
5. Show the final text and wait for an answer.
6. Publish after an explicit yes. Any edit needs a new yes.

## Privacy

- A project is private unless it is explicitly marked public.
- Private projects are filtered out before drafting, and the finished draft is checked again.
- The project list, tokens and drafts stay outside this repo. Only [an example with invented names](config/projects.example.toml) is committed.

## Documents

- [What makes a post work, and what looks AI-written](docs/research-posts.md)
- [Ways to publish to LinkedIn, and the rules on automation](docs/research-publishing.md)
- [Design proposal](docs/design.md), mostly pending
- [Writing rules the skill follows](skills/build-in-public/references/writing-rules.md)

## Layout

| Path | What it holds |
|---|---|
| `skills/build-in-public/` | The skill |
| `config/` | Example configuration |
| `tests/` | Tests for the name check, with invented projects |
| `docs/` | Research and design |

LinkedIn comes first. Publishing is meant to sit behind a small platform layer so other networks can be added later.
