# build-in-public

A Claude skill that turns what I'm working on into LinkedIn posts. Each day it suggests one post about recent work, shows it to me, and publishes it only if I say yes to that exact text.

**Status: early.** The skill can draft a post from what I tell it, using researched writing rules. It can't read projects or publish anything yet.

## How it should work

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
- [Design proposal](docs/design.md), not approved yet
- [Writing rules the skill follows](skills/build-in-public/references/writing-rules.md)

## Layout

| Path | What it holds |
|---|---|
| `skills/build-in-public/` | The skill |
| `config/` | Example configuration |
| `docs/` | Research and design |

LinkedIn comes first. Publishing is meant to sit behind a small platform layer so other networks can be added later.
