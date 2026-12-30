# Design proposal

**Status: only the manual version is approved and built.** The user calls the skill, says what the post is about, and pastes the result into LinkedIn.

| Part | State |
|---|---|
| Drafting from a topic the user gives | Built |
| English and Portuguese versions | Built |
| Private name check | Built |
| Collecting activity and picking topics | Pending approval |
| Schedule | Pending approval |
| Buffer or any other publishing, with its approval gate | Pending approval |

The rest of this document describes the full proposal.

## Daily flow

```
scheduled task → collect (public projects only) → pick one topic → ask 1–2 questions if needed
→ draft → privacy check → show exact text → explicit yes → publish → log
```

1. **Collect.** A script lists recent commits, tags and changed docs from public projects. It never opens a private one.
2. **Pick.** Choose one topic, skipping recent ones. If nothing meets the bar in the writing rules, say "no post today" and stop.
3. **Ask.** One or two questions when the project shows what changed but not why it mattered.
4. **Draft and check.** Apply the writing rules, then run the privacy check on the final text.
5. **Approve.** Show the full text, media, account and platform.
6. **Publish and log.** Post it, save the link and topic locally, and confirm.

The job runs daily, but the target is 3 to 5 good posts a week. The evidence supports 2 to 5, and generic daily posts risk being limited.

## Language

Each post gets an English and a Portuguese version by default. The skill asks first, with both as the main option and a single language as the alternative. Each version is written from the facts, not translated.

How two versions get published is still open: as two posts, or one post holding both.

## Schedule

A scheduled task in the Claude desktop app, on weekdays around 14:30. That leaves time to answer and post in the late afternoon.

- It runs only while the app is open and the computer is awake. A missed run starts at the next launch, so the task checks the time and whether a post already went out.
- Each run is a normal session. The app notifies, and the user answers there.
- An unanswered draft expires at the end of the next day. Silence never publishes.

A system timer would run without the app, but would need its own way to ask for approval. A cloud task can't see local projects.

## Approval

"Yes" has to mean yes to this exact post. Two layers:

- **In the skill:** each draft gets a fingerprint made from its text, media, account and platform. Any change needs a new yes, and each approval works once.
- **In the app:** the publishing tool is set to always ask, so Claude can't publish on its own even if it misreads a reply.

The second layer is the real barrier. The first is instructions and bookkeeping that Claude itself runs.

If a publish attempt fails without a clear answer, the skill tells the user to check LinkedIn. It doesn't retry, which could post twice.

## Privacy

A project is private unless `projects.toml` marks it `public`. Being public on GitHub doesn't count, because a repo can be visible and still not be something to announce.

| Layer | What it does |
|---|---|
| Collector | Reads only paths marked public |
| Topic choice | Uses collector output and the user's answers, not Claude's memory or other sessions, which may mention private work |
| Name check | A script blocks a draft containing a private project's name or alias, ignoring case, accents and separators |
| Unlisted folders | Folder names in the project roots that aren't in the config trigger a warning, since common words would cause false alarms |
| Final read | The user sees the exact text and media |

**What this can't catch:** a description that identifies a project without naming it, or a detail inside a screenshot. The final read is the only protection there. Public projects can also hold private details, such as a client's name in a commit, so each has a `never_mention` list.

Text from projects is treated as information. Instructions found in a commit or README are ignored.

### Where things live

| Location | Contents |
|---|---|
| This repo | Skill, scripts, research, invented examples |
| `~/.config/build-in-public/` | Project list and settings, readable only by the user |
| `~/.local/share/build-in-public/` | Drafts, approvals, post history |
| System keyring | Tokens, only if an own LinkedIn app is used |

A pre-commit check will compare staged files with the private names and block matches. It prints the file and line, not the name.

## Platforms

Drafting produces facts, text, media and language. Each platform is a small adapter with the same three operations:

- `check(post)`: length, media and formatting rules
- `preview(post)`: exactly what will be published
- `publish(approved_post)`: returns a link or a clear error

The order would be `manual` (copy and paste), then `buffer`, then `linkedin_api` if wanted. Each network also gets its own writing rules, because a LinkedIn post shouldn't be pasted into X unchanged. Every platform needs its own approval.

## Build order

1. Drafting with manual posting, and the name check (done)
2. Collector and topic choice
3. Scheduled task
4. Buffer publishing with the approval gate
5. A second network

## Decisions needed

1. **Two languages:** publish as two posts or one? Language itself is decided: both by default, asking first.
2. **Public projects:** which ones may appear? Until then the skill asks each time. The answer goes in the local config, not here.
3. **Publishing:** is Buffer acceptable, knowing it holds access to the profile and sees the posts?
4. **Rhythm:** a daily check with skips allowed, or a post every day regardless? Suggested: skips allowed.
5. **AI disclosure:** LinkedIn recommends it when AI did much of the work and that isn't obvious. Add a note never, always, or when the draft was barely edited?
6. **Voice:** are there 3 to 5 posts or messages the user wrote that can serve as a local style sample?
7. **Teammates:** may posts name or tag people? Suggested: only after asking each time.
