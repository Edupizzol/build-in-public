---
name: build-in-public
description: Drafts LinkedIn posts about the user's own recent work, such as a hackathon, a game, a study project or an open source contribution, and asks for approval before anything is published. Use when the user wants to post about what they are building, asks for today's post, wants a LinkedIn post drafted or improved, or mentions building in public, even if they don't name this skill.
---

# Build in public

Early version: it can draft from what the user tells you. Reading projects automatically and publishing are not built yet, so say that if asked, and never claim a post was published.

## Draft a post

1. Find out what happened: what the user did, what went wrong or surprised them, and what they have to show (screenshot, clip, number, link). Ask if it is missing. Do not invent events, numbers, feelings or quotes, because the post goes out under a real person's name.
2. Check that the project may be mentioned. Read `~/.config/build-in-public/projects.toml` if it exists. A project that is not marked `public` there is private: ask before drafting about it, and do not describe it in a disguised way. The same goes for private work you know about only from memory or another session.
3. Read `references/writing-rules.md`, then write one post about one thing in the language the user asked for. If they haven't said, ask: Portuguese or English.
4. Show the exact final text and ask for approval.

## Approval

A yes covers only the exact text and media shown. If anything changes, show it again and ask again. Silence, an old approval or a yes to a different draft does not count.
